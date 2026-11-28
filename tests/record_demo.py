import math, random, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from playwright.sync_api import sync_playwright
random.seed(5)
exec(open(os.path.join(os.path.dirname(__file__), "accuracy.py")).read().split("with sync_playwright()")[0].split("URL =")[0])  # imports only
URL = "file:///home/claude/gesturekey/index.html"
src = open(os.path.join(os.path.dirname(__file__), "accuracy.py")).read()
defs = src[src.index("def circle"):src.index("with sync_playwright()")]
exec(defs)

OUT = "/home/claude/demo_raw"
os.makedirs(OUT, exist_ok=True)

def cap(pg, text):
    pg.evaluate("""t=>{let d=document.getElementById('cap');if(!d){d=document.createElement('div');d.id='cap';
      d.style.cssText='position:fixed;left:0;right:0;bottom:0;padding:14px 20px;background:rgba(0,0,0,.88);color:#fff;font:600 22px system-ui;text-align:center;z-index:99';document.body.appendChild(d)}d.textContent=t}""", text)

with sync_playwright() as p:
    b = p.chromium.launch(executable_path="/usr/bin/google-chrome", args=["--no-sandbox"])
    ctx = b.new_context(viewport={"width": 1100, "height": 780}, record_video_dir=OUT, record_video_size={"width": 1100, "height": 780})
    pg = ctx.new_page(); pg.goto(URL); pg.evaluate("localStorage.clear()"); pg.reload(); pg.uncheck("#speak")
    cap(pg, "GestureKey: draw YOUR OWN gestures; a tiny neural net learns them on your device"); pg.wait_for_timeout(3500)
    cap(pg, "Problem: tremor, stroke or cerebral palsy make standard gestures and tiny buttons hard to use"); pg.wait_for_timeout(3500)
    cap(pg, "Step 1: teach each gesture 3 times, in your own shaky style")
    for name, t in TEMPL:
        pg.locator(f'[data-teach="{name}"]').click()
        cap(pg, f"Teaching “{name}” (3 examples)")
        for _ in range(3): draw(pg, hand(t, 2.5)); pg.wait_for_timeout(250)
    cap(pg, "Step 2: train. Tremor tolerance adds simulated hand shake to every example"); pg.wait_for_timeout(1500)
    pg.click("#train"); pg.wait_for_function("document.getElementById('status').textContent.startsWith('Trained')", timeout=60000)
    cap(pg, "Trained in about 3 seconds, 100% on the device. Nothing is uploaded"); pg.wait_for_timeout(3000)
    pg.click("#eval"); pg.wait_for_function("window.__holdout", timeout=60000)
    cap(pg, "Honest hold-out test: strokes the network never saw during training"); pg.wait_for_timeout(3500)
    pg.click("#mUse")
    cap(pg, "Step 3: Use mode. Even with a much shakier hand, the right phrase is chosen")
    for name, t in TEMPL:
        draw(pg, hand(t, 5.0)); pg.wait_for_timeout(1500)
    cap(pg, "Safety: a random scribble is rejected. The app never says something you did not mean")
    for _ in range(2):
        draw(pg, [(random.uniform(80, 520), random.uniform(60, 380)) for _ in range(40)]); pg.wait_for_timeout(2200)
    cap(pg, "Synthetic test: 180/180 correct at 3 tremor levels, 0/25 random scribbles accepted"); pg.wait_for_timeout(4000)
    cap(pg, "Built with Claude (AI-assisted). Open source, MIT. github.com/17291856/gesturekey"); pg.wait_for_timeout(3500)
    ctx.close(); b.close()
print(os.listdir(OUT))
