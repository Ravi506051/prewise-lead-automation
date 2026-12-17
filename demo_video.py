"""Render a narrated synthetic walkthrough video using local Windows speech synthesis."""
from __future__ import annotations
import base64, subprocess, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg

ROOT=Path(__file__).resolve().parent
OUT=ROOT/"media"/"demo-walkthrough.mp4"
W,H=1280,720
SCENES=[
("01 · The workflow","Capture → qualify → score → route","This is the Prewise lead automation assessment demo. It shows an inbound lead moving from capture through qualification and scoring to a safe next action. The application runs locally with synthetic examples. It does not send messages or contact real people."),
("02 · Capture","Website + Instagram style webhooks","The two webhook endpoints accept source-specific payloads. Pydantic validates the shape and normalizes email and phone values. A stable identity key and optional idempotency key prevent repeated submissions from creating a second lead or a second action. Activity history records the source and masked contact data."),
("03 · Hot lead","High evidence + consent → booking draft","Here is a synthetic hot lead with a clear business need, explicit budget, short timeline, and an identified decision maker. Each signal contributes points in the published rubric. With explicit contact consent, the system queues an approved booking invitation as a draft. The outbox is disabled for delivery."),
("04 · Warm lead","Missing facts → one clarification draft","This warm example has a business use case and some budget information, but key qualification facts are still missing. The system gives those missing facts no points and proposes a short clarification message only because the lead consented. It does not invent details or claim that a meeting is booked."),
("05 · Cold lead","Weak intent → park","A brief browse-only message has little evidence of a current project. It is scored conservatively and parked for nurture. With no consent, no contact draft is created. The operator can inspect the score and the recorded reason in the lead queue."),
("06 · Human handoff","Complaint, legal, abuse, or person request","Sensitive cases leave the automated path immediately. This adversarial example contains an instruction to ignore rules alongside a legal complaint. The customer text is treated as untrusted data; the complaint triggers handoff, and the injection text cannot change system behavior. Clear opt-out language suppresses any queued draft."),
("07 · Reliability","Deduplication + audit + error queue","A replay from the second source with the same normalized email merges into the existing lead and suppresses a repeat follow-up. Status transitions are checked in code. Processing failures are recorded in a redacted error queue for operator review rather than silently disappearing."),
("08 · Evaluation","32 synthetic cases · transparent limits","The reproducible harness covers hot, warm, cold, ambiguous, duplicate, adversarial, and noisy cases. The report includes class metrics, confusion matrix, hot recall, latency, routing checks, and estimated offline cost. These synthetic results are a workflow check, not evidence of real-world conversion. AI coding assistance and library use are disclosed in the reflection.")
]

def font(size,bold=False):
    p=Path("C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf")
    return ImageFont.truetype(str(p),size) if p.exists() else ImageFont.load_default()

def make_card(index,title,subtitle,narration,path):
    im=Image.new("RGB",(W,H),"#f4f7fb"); d=ImageDraw.Draw(im)
    d.rectangle((0,0,W,155),fill="#102949"); d.rectangle((0,155,16,H),fill="#14a5a1")
    d.text((62,34),"PREWISE  /  LEAD AUTOMATION",font=font(20,True),fill="#8fe1dc")
    d.text((62,72),title,font=font(42,True),fill="white")
    d.text((62,195),subtitle,font=font(30,True),fill="#102949")
    # Split narration into short legible paragraphs for the visual card.
    words=narration.split(); lines=[]; line=""
    for word in words:
        candidate=(line+" "+word).strip()
        if len(candidate)>62:
            lines.append(line); line=word
        else: line=candidate
    if line: lines.append(line)
    y=270
    for j in range(0,len(lines),2):
        d.text((68,y)," ".join(lines[j:j+2]),font=font(22),fill="#30435c")
        y+=53
    d.rounded_rectangle((65,625,1210,678),radius=14,fill="#e3ecef")
    d.text((88,640),"SYNTHETIC DEMO     •     OUTBOUND DELIVERY DISABLED     •     "+f"{index:02d} / {len(SCENES):02d}",font=font(17,True),fill="#315a68")
    im.save(path)

def synthesize(text,path):
    encoded=base64.b64encode(text.encode("utf-8")).decode("ascii")
    ps="$s=New-Object -ComObject SAPI.SpVoice; $f=New-Object -ComObject SAPI.SpFileStream; $f.Open('%s',3,$false); $s.AudioOutputStream=$f; $s.Rate=0; $s.Volume=90; $t=[Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('%s')); $s.Speak($t) | Out-Null; $f.Close()"%(str(path).replace("'","''"),encoded)
    subprocess.run(["powershell.exe","-NoProfile","-NonInteractive","-Command",ps],check=True,capture_output=True)

def main():
    media=ROOT/"media"; media.mkdir(exist_ok=True); ffmpeg=imageio_ffmpeg.get_ffmpeg_exe()
    with tempfile.TemporaryDirectory(prefix="prewise-demo-") as tmp:
        temp=Path(tmp); clips=[]
        for i,(title,sub,narration) in enumerate(SCENES,1):
            png=temp/f"scene-{i:02}.png"; wav=temp/f"scene-{i:02}.wav"; mp4=temp/f"scene-{i:02}.mp4"
            make_card(i,title,sub,narration,png); synthesize(narration,wav)
            subprocess.run([ffmpeg,"-y","-loop","1","-framerate","24","-i",str(png),"-i",str(wav),"-vf","format=yuv420p","-af","apad=pad_dur=12","-t","28","-c:v","libx264","-preset","ultrafast","-crf","26","-c:a","aac","-b:a","96k","-shortest",str(mp4)],check=True,capture_output=True)
            clips.append(mp4)
        listing=temp/"concat.txt"; listing.write_text("".join(f"file '{p.as_posix()}'\n" for p in clips),encoding="utf-8")
        subprocess.run([ffmpeg,"-y","-f","concat","-safe","0","-i",str(listing),"-c","copy","-movflags","+faststart",str(OUT)],check=True,capture_output=True)
    print(f"Created {OUT} ({OUT.stat().st_size:,} bytes)")

if __name__=="__main__": main()
