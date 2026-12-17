"""Record a 3-minute browser walkthrough of the local demo using Playwright."""
from __future__ import annotations
import asyncio, os, shutil, socket, subprocess, time
from pathlib import Path
from playwright.async_api import async_playwright
import imageio_ffmpeg

ROOT=Path(__file__).resolve().parent
PYTHON=ROOT/".venv"/"Scripts"/"python.exe"
OUTPUT=ROOT/"media"/"demo-screen-recording.mp4"
PORT=8765
STEPS=[
("CAPTURE","Two source webhooks feed one validated lead pipeline."),
("HOT LEAD","Explicit need, budget, timeline and authority earn a hot score."),
("WARM LEAD","Incomplete qualification receives a consent-gated clarification draft."),
("COLD LEAD","Low intent is parked; no contact draft is created."),
("SENSITIVE CASE","Legal complaint and human request route directly to operator review."),
("CROSS-SOURCE DEDUPE","Same normalized identity merges across website and Instagram."),
("OPT-OUT","Stop requests suppress every pending message draft.")
]

async def main():
    (ROOT/"media").mkdir(exist_ok=True)
    shutil.rmtree(ROOT/"media"/"raw",ignore_errors=True)
    db=(ROOT/"data"/"screen-demo.sqlite3").resolve(); db.parent.mkdir(exist_ok=True)
    for suffix in ("", "-wal", "-shm"):
        candidate=Path(str(db)+suffix)
        if candidate.exists() and candidate.is_file() and ROOT in candidate.parents: candidate.unlink()
    env=os.environ.copy(); env["DATABASE_URL"]="sqlite:///"+db.as_posix()
    server=subprocess.Popen([str(PYTHON),"-m","uvicorn","app.main:app","--host","127.0.0.1","--port",str(PORT)],cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    try:
        for _ in range(60):
            try:
                with socket.create_connection(("127.0.0.1",PORT),timeout=.3): break
            except OSError: time.sleep(.5)
        async with async_playwright() as p:
            browser=await p.chromium.launch(headless=True)
            context=await browser.new_context(viewport={"width":1280,"height":720},record_video_dir=str(ROOT/"media"/"raw"),record_video_size={"width":1280,"height":720})
            page=await context.new_page(); await page.goto(f"http://127.0.0.1:{PORT}",wait_until="networkidle")
            await page.add_style_tag(content="*{scrollbar-width:none!important}")
            async def caption(idx):
                title,body=STEPS[idx]
                await page.evaluate("""([title,body])=>{let e=document.getElementById('demo-caption');if(!e){e=document.createElement('div');e.id='demo-caption';document.body.appendChild(e);Object.assign(e.style,{position:'fixed',left:'0',right:'0',bottom:'0',zIndex:'99999',padding:'16px 32px',background:'rgba(8,30,52,.94)',color:'white',font:'bold 20px Segoe UI',boxShadow:'0 -4px 14px #0004'});}e.innerHTML='<span style=\"color:#8fe1dc\">'+title+'</span><br><span style=\"font-size:16px;font-weight:400\">'+body+'</span>'; }""",[title,body])
            async def show(idx): await caption(idx); await page.wait_for_timeout(26000)
            await show(0)
            async def submit(name,email,company,message,consent=True,source="website"):
                await page.locator("#src").select_option(source)
                await page.locator("#name").fill(name); await page.locator("#email").fill(email); await page.locator("#company").fill(company)
                await page.locator("#message").fill(message)
                if consent: await page.locator("#consent").check()
                else: await page.locator("#consent").uncheck()
                await page.locator("button").click(); await page.wait_for_timeout(1200)
            await submit("Asha Demo","asha@example.test","Northstar","We need an AI lead workflow for our sales team, budget $12000, within 2 weeks. I am the founder and can approve.")
            response=await page.request.get(f"http://127.0.0.1:{PORT}/leads")
            hot_id=(await response.json())[0]["id"]
            await show(1)
            await submit("Nikhil Demo","nikhil@example.test","Bluebird","Our company wants help automating lead follow-up, budget around $5000. We are exploring options for later this quarter.")
            await show(2)
            await submit("Mira Demo","mira@example.test","","Just browsing, maybe someday.",False)
            await show(3)
            await submit("Case Demo","case@example.test","","I have a legal complaint and want to speak to a human representative.",False)
            await show(4)
            await submit("Dev Demo","dev@example.test","Orbit","We need CRM lead routing, budget $9000, within 21 days. I am the founder and can approve.")
            await submit("Dev Demo","dev@example.test","Orbit","Same request received on Instagram.",True,"instagram")
            await show(5)
            await page.request.post(f"http://127.0.0.1:{PORT}/leads/{hot_id}/opt-out")
            await page.reload(wait_until="networkidle"); await show(6)
            await context.close(); await browser.close()
        webm=max((p for p in (ROOT/"media"/"raw").glob("*.webm") if p.stat().st_size>0),key=lambda p:p.stat().st_mtime)
        ffmpeg=imageio_ffmpeg.get_ffmpeg_exe()
        subprocess.run([ffmpeg,"-y","-i",str(webm),"-vf","scale=1280:720,fps=24,format=yuv420p","-c:v","libx264","-preset","ultrafast","-crf","25","-an","-movflags","+faststart",str(OUTPUT)],check=True,capture_output=True)
        shutil.rmtree(ROOT/"media"/"raw",ignore_errors=True)
        print(f"Created screen recording: {OUTPUT} ({OUTPUT.stat().st_size:,} bytes)")
    finally:
        server.terminate()
        try: server.wait(timeout=8)
        except subprocess.TimeoutExpired: server.kill()

if __name__=="__main__": asyncio.run(main())
