"""Drives the real GestureKey UI with synthetic hand-drawn strokes and measures accuracy.
Teach: 4 examples/gesture at tremor sigma TEACH. Test: N fresh strokes/gesture at several tremor levels.
Synthetic strokes are NOT real human data -- see README for the caveat."""
import math, random, json, sys
from playwright.sync_api import sync_playwright

random.seed(int(sys.argv[1]) if len(sys.argv) > 1 else 1)
URL = "file:///home/claude/gesturekey/index.html"

def circle(n=70): return [(math.cos(-math.pi/2+2*math.pi*t/(n-1)), math.sin(-math.pi/2+2*math.pi*t/(n-1))) for t in range(n)]
def zig(n=70):
    pts=[(-1,-1),(1,-1),(-1,1),(1,1)];return poly(pts,n)
def check(n=70): return poly([(-1,0.1),(-0.4,0.8),(1,-0.9)],n)
def slash(n=70): return poly([(-1,0.6),(1,-0.6)],n)
def caret(n=70): return poly([(-1,0.8),(0,-0.9),(1,0.8)],n)
def poly(pts,n):
    L=[math.dist(pts[i],pts[i+1]) for i in range(len(pts)-1)];T=sum(L);out=[]
    for k in range(n):
        d=T*k/(n-1);i=0
        while i<len(L)-1 and d>L[i]: d-=L[i];i+=1
        t=d/L[i] if L[i] else 0
        out.append((pts[i][0]+t*(pts[i+1][0]-pts[i][0]),pts[i][1]+t*(pts[i+1][1]-pts[i][1])))
    return out
TEMPL=[("Water",circle()),("Help",zig()),("Yes",check()),("No",slash()),("Thanks",caret())]

def hand(pts, tremor, cx=300, cy=220, size=170):
    th=random.gauss(0,0.12); sx=1+random.gauss(0,0.1); sy=1+random.gauss(0,0.1)
    f=random.uniform(2,6); ph=random.uniform(0,6.28); amp=tremor*1.6
    out=[]
    for i,(x,y) in enumerate(pts):
        x*=sx;y*=sy;rx=x*math.cos(th)-y*math.sin(th);ry=x*math.sin(th)+y*math.cos(th)
        w=math.sin(i/len(pts)*f*6.28+ph)*amp
        out.append((cx+random.gauss(0,12)+rx*size/1+w+random.gauss(0,tremor*0.9),
                    cy+random.gauss(0,12)+ry*size/1+math.cos(i/len(pts)*f*6.28+ph)*amp+random.gauss(0,tremor*0.9)))
    return out

def draw(page, stroke):
    box=page.locator("#pad").bounding_box()
    page.mouse.move(box["x"]+stroke[0][0],box["y"]+stroke[0][1]);page.mouse.down()
    for x,y in stroke[1:]: page.mouse.move(box["x"]+x,box["y"]+y)
    page.mouse.up()

with sync_playwright() as p:
    b=p.chromium.launch(executable_path="/usr/bin/google-chrome",args=["--no-sandbox"])
    pg=b.new_page(viewport={"width":1100,"height":780});pg.goto(URL)
    pg.evaluate("localStorage.clear()");pg.reload()
    teach_t=2.0
    for gi,(name,t) in enumerate(TEMPL):
        pg.locator(f'[data-teach="{name}"]').click()
        for _ in range(4): draw(pg,hand(t,teach_t))
    pg.click("#train");pg.wait_for_function("document.getElementById('status').textContent.startsWith('Trained')",timeout=60000)
    print(pg.inner_text("#status"))
    pg.click("#eval");pg.wait_for_function("window.__holdout",timeout=60000);print(pg.inner_text("#status"))
    pg.click("#mUse");pg.uncheck("#speak")
    res={}
    for tr in (1.0,3.0,5.0):
        ok=rej=wrong=tot=0
        for name,t in TEMPL:
            for _ in range(12):
                pg.evaluate("window.__last=null");draw(pg,hand(t,tr));tot+=1
                sub=pg.inner_text("#out .sub")
                spoken=pg.evaluate("document.getElementById('out').className")=="ok"
                if spoken and sub.startswith(name+" "): ok+=1
                elif not spoken: rej+=1
                else: wrong+=1
        res[tr]=dict(correct=ok,rejected=rej,wrong=wrong,total=tot)
        print("tremor",tr,res[tr])
    # junk scribbles must not be spoken
    junk=0
    for _ in range(25):
        s=[(random.uniform(60,540),random.uniform(60,380)) for _ in range(40)]
        pg.evaluate("window.__last=null");draw(pg,s)
        if pg.evaluate("document.getElementById('out').className")=="ok": junk+=1
    print("random scribbles wrongly accepted:",junk,"/ 25")
    res["junk_accepted"]=junk
    pg.screenshot(path="/home/claude/gesturekey/tests/last.png")
    json.dump(res,open("/home/claude/gesturekey/tests/results.json","w"),indent=1)
    b.close()
