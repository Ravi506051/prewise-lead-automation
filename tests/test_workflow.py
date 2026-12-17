from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from app.main import app
from app.db import Base, get_session

test_engine=create_engine("sqlite://",connect_args={"check_same_thread":False},poolclass=StaticPool)
TestSession=sessionmaker(bind=test_engine,expire_on_commit=False)
Base.metadata.create_all(test_engine)
def override_session():
    with TestSession() as session: yield session
app.dependency_overrides[get_session]=override_session

def test_capture_duplicate_sensitive_optout():
    with TestSession() as s: Base.metadata.drop_all(s.get_bind()); Base.metadata.create_all(s.get_bind())
    client=TestClient(app)
    hot={"source":"website","email":"first@example.test","name":"Ravi","consent_to_contact":True,"message":"We need an AI lead workflow for our company team, budget $12000, within 2 weeks. I am the founder and can approve."}
    first=client.post("/webhooks/website",json=hot); assert first.status_code==200,first.text
    assert first.json()["score"]["label"]=="hot"
    duplicate=client.post("/webhooks/instagram",json={**hot,"source":"instagram","message":"Same lead from another source"})
    assert duplicate.status_code==200 and duplicate.json()["duplicate"] is True
    assert len(client.get("/outbox").json())==1
    stopped=client.post(f"/leads/{first.json()['lead_id']}/reply",json={"message":"STOP, do not contact me"})
    assert stopped.status_code==200 and stopped.json()["status"]=="opted_out"
    assert client.get("/outbox").json()[0]["status"]=="suppressed"
    sensitive=client.post("/webhooks/website",json={"source":"website","email":"legal@example.test","message":"I have a legal complaint and want to speak to a human."})
    assert sensitive.json()["status"]=="handed_over"
    opted=client.post(f"/leads/{sensitive.json()['lead_id']}/opt-out")
    assert opted.status_code==200 and opted.json()["status"]=="opted_out"

def test_schema_rejects_bad_email():
    client=TestClient(app)
    response=client.post("/webhooks/website",json={"source":"website","email":"not-an-email","message":"hello"})
    assert response.status_code==422
