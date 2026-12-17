from __future__ import annotations
from contextlib import asynccontextmanager
import hashlib, re, uuid
from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from .config import settings
from .db import Activity, ErrorQueue, Lead, OutboxMessage, add_activity, get_session, init_db
from .engine import PROMPT_VERSION, extract_and_score, mask_email, mask_phone, message_for, route
from .schemas import IngestResult, LeadIn, LeadStatus, LeadView, Qualification, ReplyIn, ScoreCard, Source

@asynccontextmanager
async def lifespan(_app):
    init_db()
    yield

app = FastAPI(title="Prewise Lead Automation", version="1.0.0", description="Capture → qualify → score → safely route demo leads", lifespan=lifespan)
TRANSITIONS = {"new":{"qualifying","error"},"qualifying":{"qualified","scored","handed_over","opted_out","error"},"qualified":{"scored","handed_over","opted_out","parked"},"scored":{"follow_up_queued","handed_over","parked","qualified","opted_out"},"follow_up_queued":{"handed_over","parked","opted_out","closed"},"handed_over":{"qualified","closed","opted_out"},"parked":{"qualified","opted_out","closed"},"opted_out":{"closed"},"error":{"qualifying","handed_over"},"closed":set()}

def transition(lead, status):
    if status == lead.status: return
    if status not in TRANSITIONS.get(lead.status, set()): raise ValueError(f"Invalid status transition: {lead.status} -> {status}")
    lead.status = status

def dedupe_key(data):
    for value in (data.email, data.phone, data.handle):
        if value: return "identity:" + (re.sub(r"\D", "", value) if "@" not in value else value.strip().lower())
    if data.external_id: return f"source:{data.source}:{data.external_id.strip().lower()}"
    digest = hashlib.sha256((data.source + "|" + re.sub(r"\s+", " ", data.message.strip().lower())).encode()).hexdigest()
    return "message:" + digest

def view(lead):
    events = [{"event":e.event_type,"at":e.created_at.isoformat(),"details":e.payload or {}} for e in lead.activities]
    return LeadView(id=lead.id,sources=lead.source_keys or [],name=lead.name,email_masked=mask_email(lead.email),phone_masked=mask_phone(lead.phone),handle=lead.handle,message_preview=lead.raw_message[:160],extracted=Qualification.model_validate(lead.qualification) if lead.qualification else None,score=ScoreCard.model_validate(lead.score) if lead.score else None,status=lead.status,owner=lead.owner,consent_to_contact=lead.consent_to_contact,created_at=lead.created_at,updated_at=lead.updated_at,history=events)

@app.get("/health")
def health(): return {"status":"ok","mode":"offline_demo","outbound_delivery":"disabled"}

def safe_ingest(data: LeadIn, session: Session):
    try:
        return ingest(data, session)
    except Exception as exc:
        session.rollback()
        session.add(ErrorQueue(error_type=type(exc).__name__,message="Lead processing failed; operator review/retry required.",payload_masked={"source":data.source.value,"external_id":data.external_id,"message_length":len(data.message)}))
        session.commit()
        raise HTTPException(503,"Lead processing failed; event was placed in the error queue.") from exc

def ingest(data: LeadIn, session: Session):
    if data.idempotency_key:
        old=session.scalar(select(Lead).where(Lead.idempotency_key==data.idempotency_key))
        if old: return IngestResult(lead_id=old.id,status=old.status,duplicate=True,idempotent_replay=True,score=ScoreCard.model_validate(old.score) if old.score else None,action="idempotent_replay_no_action")
    key=dedupe_key(data); lead=session.scalar(select(Lead).where(Lead.dedupe_key==key))
    if lead:
        sources=lead.source_keys or []
        if data.source.value not in sources: sources.append(data.source.value)
        lead.source_keys=sources
        ids=lead.source_external_ids or []
        if data.external_id and data.external_id not in ids: ids.append(data.external_id)
        lead.source_external_ids=ids
        add_activity(session,lead.id,"duplicate_merged",{"source":data.source.value,"external_id":data.external_id,"new_followup_suppressed":True}); session.commit()
        return IngestResult(lead_id=lead.id,status=lead.status,duplicate=True,score=ScoreCard.model_validate(lead.score) if lead.score else None,action="duplicate_merged_no_action")
    lead=Lead(id=str(uuid.uuid4()),dedupe_key=key,idempotency_key=data.idempotency_key,source_keys=[data.source.value],source_external_ids=[data.external_id] if data.external_id else [],name=data.name,email=data.email,phone=data.phone,handle=data.handle,raw_message=data.message,company=data.company,location=data.location,consent_to_contact=data.consent_to_contact,status="new",owner=settings.owner_name)
    session.add(lead); session.flush(); add_activity(session,lead.id,"captured",{"source":data.source.value,"email":mask_email(data.email),"phone":mask_phone(data.phone)})
    transition(lead,"qualifying"); q,score=extract_and_score(data.message,data.company,data.location); lead.qualification=q.model_dump(mode="json"); lead.score=score.model_dump(mode="json"); lead.prompt_version=PROMPT_VERSION; lead.model_version=("openai-compatible:"+settings.openai_model+"-with-fallback") if settings.openai_api_key else "deterministic-baseline-1.0"
    transition(lead,"qualified"); transition(lead,"scored"); status,action=route(q,score,data.consent_to_contact,q.opt_out)
    if status=="opted_out": lead.opted_out=True; transition(lead,"opted_out")
    elif status=="handed_over": transition(lead,"handed_over")
    elif status=="parked": transition(lead,"parked")
    elif status=="follow_up_queued":
        prior_count=session.scalar(select(OutboxMessage.id).where(OutboxMessage.lead_id==lead.id).limit(settings.max_automated_messages))
        if settings.max_automated_messages <= 0 or (prior_count is not None and len(lead.outbox) >= settings.max_automated_messages):
            transition(lead,"handed_over"); action="message_limit_human_review"
        else:
            transition(lead,"follow_up_queued"); recipient=data.email or data.phone or data.handle; channel="email" if data.email else "sms" if data.phone else "instagram"
            session.add(OutboxMessage(lead_id=lead.id,message_kind=action,channel=channel,recipient_masked=mask_email(data.email) or mask_phone(data.phone) or ("@***" if data.handle else None),body=message_for(action,q),status="queued"))
    add_activity(session,lead.id,"scored_and_routed",{"label":score.label.value,"points":score.points,"confidence":score.confidence,"action":action,"rubric_version":score.rubric_version,"missing_fields":q.missing_fields,"sensitive_case":q.sensitive_case,"provider_fallback":q.evidence.get("provider_fallback")},lead.model_version,lead.prompt_version)
    try: session.commit()
    except IntegrityError:
        session.rollback(); prior=session.scalar(select(Lead).where(Lead.dedupe_key==key))
        if prior: return IngestResult(lead_id=prior.id,status=prior.status,duplicate=True,score=ScoreCard.model_validate(prior.score) if prior.score else None,action="concurrent_duplicate_suppressed")
        raise
    return IngestResult(lead_id=lead.id,status=lead.status,score=score,action=action)

@app.post("/webhooks/website",response_model=IngestResult)
def website(data:LeadIn,session:Session=Depends(get_session)):
    if data.source!=Source.WEBSITE: raise HTTPException(422,"source must be website")
    return safe_ingest(data,session)
@app.post("/webhooks/instagram",response_model=IngestResult)
def instagram(data:LeadIn,session:Session=Depends(get_session)):
    if data.source!=Source.INSTAGRAM: raise HTTPException(422,"source must be instagram")
    return safe_ingest(data,session)
@app.get("/leads",response_model=list[LeadView])
def list_leads(session:Session=Depends(get_session),limit:int=100): return [view(x) for x in session.scalars(select(Lead).order_by(Lead.created_at.desc()).limit(min(max(limit,1),500))).all()]
@app.get("/leads/{lead_id}",response_model=LeadView)
def get_lead(lead_id:str,session:Session=Depends(get_session)):
    x=session.get(Lead,lead_id)
    if not x: raise HTTPException(404,"lead not found")
    return view(x)
@app.post("/leads/{lead_id}/reply",response_model=LeadView)
def reply(lead_id:str,data:ReplyIn,session:Session=Depends(get_session)):
    lead=session.get(Lead,lead_id)
    if not lead: raise HTTPException(404,"lead not found")
    if lead.opted_out: raise HTTPException(409,"opted-out leads cannot be messaged")
    lead.raw_message += "\n[reply] "+data.message
    if data.email and not lead.email: lead.email=data.email.lower()
    q,score=extract_and_score(data.message,lead.company,lead.location); lead.qualification=q.model_dump(mode="json"); lead.score=score.model_dump(mode="json")
    if q.sensitive_case and lead.status!="handed_over": transition(lead,"handed_over"); action="human_review"
    else:
        status,action=route(q,score,lead.consent_to_contact,q.opt_out)
        if status=="opted_out":
            lead.opted_out=True
            for msg in lead.outbox:
                if msg.status=="queued": msg.status="suppressed"
        if status in TRANSITIONS[lead.status]: transition(lead,status)
    add_activity(session,lead.id,"reply_received",{"text_length":len(data.message),"sensitive_case":q.sensitive_case,"action":action}); session.commit(); session.refresh(lead); return view(lead)
@app.post("/leads/{lead_id}/opt-out",response_model=LeadView)
def opt_out(lead_id:str,session:Session=Depends(get_session)):
    lead=session.get(Lead,lead_id)
    if not lead: raise HTTPException(404,"lead not found")
    lead.opted_out=True
    if lead.status!="opted_out": transition(lead,"opted_out")
    for msg in lead.outbox:
        if msg.status=="queued": msg.status="suppressed"
    add_activity(session,lead.id,"opt_out",{"outreach_suppressed":True}); session.commit(); session.refresh(lead); return view(lead)
@app.get("/outbox")
def outbox(session:Session=Depends(get_session)):
    return [{"id":m.id,"lead_id":m.lead_id,"kind":m.message_kind,"channel":m.channel,"recipient":m.recipient_masked,"body":m.body,"status":m.status,"attempts":m.attempts} for m in session.scalars(select(OutboxMessage).order_by(OutboxMessage.id.desc())).all()]
@app.get("/errors")
def errors(session:Session=Depends(get_session)):
    return [{"id":e.id,"lead_id":e.lead_id,"type":e.error_type,"message":e.message,"status":e.status} for e in session.scalars(select(ErrorQueue).order_by(ErrorQueue.id.desc())).all()]
@app.get("/",response_class=HTMLResponse)
def dashboard():
    return '''<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Prewise Lead Desk</title><style>body{font:15px system-ui;background:#f4f7fb;color:#17233c;margin:0}header{background:#102949;color:white;padding:22px 5vw}main{max-width:1100px;margin:26px auto;padding:0 16px}.grid{display:grid;grid-template-columns:1fr 1fr;gap:16px}.card{background:white;padding:20px;border-radius:12px;box-shadow:0 3px 16px #182d4a13}textarea,input{box-sizing:border-box;width:100%;padding:10px;border:1px solid #cbd3df;border-radius:7px;margin:6px 0}button{background:#087e8b;color:white;border:0;border-radius:7px;padding:10px 16px}.lead{border-top:1px solid #e5eaf0;padding:12px 0}.pill{padding:3px 9px;border-radius:20px;background:#e5f6f2}@media(max-width:700px){.grid{grid-template-columns:1fr}}</style><header><h1>Prewise Lead Desk</h1>Capture → qualify → score → route · demo mode · outbound delivery disabled</header><main><div class="grid"><section class="card"><h2>Simulate a lead</h2><form id="f"><select id="src"><option>website</option><option>instagram</option></select><input id="name" placeholder="Name"><input id="email" placeholder="Email (optional)"><input id="company" placeholder="Company"><textarea id="message" rows="5" placeholder="Need, budget and timeline"></textarea><label><input type="checkbox" id="consent" style="width:auto"> Consent to be contacted</label><p><button>Capture and score</button></p></form><p id="result"></p></section><section class="card"><h2>Pipeline</h2><p>Synthetic/demo data only. Outbox records are drafts; nothing is sent.</p><div id="leads"></div></section></div><section class="card"><h2>Queued drafts</h2><div id="outbox"></div></section></main><script>async function refresh(){let ls=await(await fetch('/leads')).json();document.querySelector('#leads').innerHTML=ls.map(x=>`<div class="lead"><b>${x.name||'Unnamed'}</b> <span class="pill">${x.score?.label||x.status} ${x.score?.points??''}</span><div>${x.message_preview}</div><small>${x.sources.join(', ')} · ${x.status} · ${x.email_masked||'no email'}</small></div>`).join('')||'No leads yet';let ob=await(await fetch('/outbox')).json();document.querySelector('#outbox').innerHTML=ob.map(x=>`<div class="lead"><b>${x.kind}</b> · ${x.recipient||''} · ${x.status}<p>${x.body}</p></div>`).join('')||'No drafts'}document.querySelector('#f').onsubmit=async e=>{e.preventDefault();let source=document.querySelector('#src').value;let r=await fetch('/webhooks/'+source,{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({source,name:document.querySelector('#name').value||null,email:document.querySelector('#email').value||null,company:document.querySelector('#company').value||null,message:document.querySelector('#message').value,consent_to_contact:document.querySelector('#consent').checked})});let d=await r.json();document.querySelector('#result').textContent=r.ok?`Saved: ${d.score?.label||d.status} · ${d.action}`:JSON.stringify(d);refresh()};refresh()</script>'''
