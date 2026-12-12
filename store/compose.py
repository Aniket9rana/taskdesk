#!/usr/bin/env python3
"""Frame the raw app screenshots for the App Store and Google Play: a caption on top, the screen in a plain phone frame
below it. Raw shots: iPhone/iPad from scripts/ios-shots.sh (SHOTS_ONLY=store), Android from the emulator (README).

  python3 store/compose.py <raw dir> <out dir> <target>     target: iphone | ipad | play | feature

Captions and order: store/shots.json. Renders with headless Chrome; the font is Geist (store/fonts, OFL).
"""
import json, os, subprocess, sys, tempfile, pathlib, html

HERE = pathlib.Path(__file__).resolve().parent
CHROME = os.environ.get("CHROME", "google-chrome")
SIZES = {"iphone": (1320, 2868), "ipad": (2064, 2752), "play": (1080, 1920), "feature": (1024, 500)}

CSS = """
@font-face{font-family:Geist;src:url('%(font)s') format('woff2');font-weight:100 900}
*{margin:0;padding:0;box-sizing:border-box}
html,body{width:%(w)dpx;height:%(h)dpx;overflow:hidden}
body{font-family:Geist,sans-serif;background:var(--bg);color:var(--ink);position:relative;-webkit-font-smoothing:antialiased}
.light{--bg:#f3f1ee;--ink:#1c1917;--sub:#78716c;--frame:#1c1917;--edge:#3a3633}
.dark{--bg:#1c1917;--ink:#fafaf9;--sub:#a8a29e;--frame:#0c0a09;--edge:#44403c}
.cap{position:absolute;left:var(--pad);right:var(--pad);top:var(--top)}
h1{font-weight:620;font-size:var(--h);line-height:1.04;letter-spacing:-.032em;text-wrap:balance}
p{margin-top:calc(var(--h)*.36);font-size:var(--s);line-height:1.3;color:var(--sub);font-weight:430;letter-spacing:-.01em;text-wrap:balance}
.dev{position:absolute;left:50%%;transform:translateX(-50%%);top:var(--dtop);width:var(--dw);padding:var(--bz);background:var(--frame);
  border-radius:var(--r);box-shadow:0 0 0 calc(var(--bz)*.12) var(--edge) inset,0 calc(var(--h)*.5) calc(var(--h)*1.2) rgba(28,25,23,.16)}
.dev img{display:block;width:100%%;border-radius:calc(var(--r) - var(--bz))}
"""

def page(target, shot, raw, dark):
    w, h = SIZES[target]
    if target == "iphone":
        v = dict(pad=112, top=200, h=112, s=50, dtop=690, dw=1140, bz=26, r=150)
    elif target == "ipad":
        v = dict(pad=190, top=210, h=128, s=56, dtop=720, dw=1760, bz=30, r=96)
    else:  # play, 9:16
        v = dict(pad=84, top=112, h=92, s=38, dtop=500, dw=936, bz=20, r=108)
    style = ";".join(f"--{k}:{x}px" for k, x in v.items())
    css = CSS % {"font": (HERE / "fonts/geist.woff2").as_uri(), "w": w, "h": h}
    sub = f"<p>{html.escape(shot['sub'])}</p>" if shot.get("sub") else ""
    return (f"<!doctype html><meta charset=utf-8><style>{css}</style><body class='{'dark' if dark else 'light'}' style='{style}'>"
            f"<div class=cap><h1>{html.escape(shot['title'])}</h1>{sub}</div>"
            f"<div class=dev><img src='{pathlib.Path(raw).resolve().as_uri()}'></div></body>")

def render(doc, out, w, h):
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False) as f:
        f.write(doc)
    subprocess.run([CHROME, "--headless=new", "--hide-scrollbars", "--allow-file-access-from-files", "--force-device-scale-factor=1",
                    f"--window-size={w},{h}", f"--screenshot={out}", "file://" + f.name], check=True, capture_output=True)
    os.unlink(f.name)
    # The stores want no alpha channel.
    from PIL import Image
    Image.open(out).convert("RGB").save(out)

FEATURE = """<!doctype html><meta charset=utf-8><style>%(css)s
body{background:#1c1917;color:#fafaf9}
.brand{position:absolute;left:72px;top:64px;display:flex;align-items:center;gap:14px;font-size:26px;font-weight:600;letter-spacing:-.02em}
.brand img{width:44px;height:44px;border-radius:11px}
.h{position:absolute;left:72px;top:176px;font-size:62px;font-weight:620;line-height:1.04;letter-spacing:-.034em}
.s{position:absolute;left:72px;top:330px;font-size:23px;color:#a8a29e;line-height:1.35;width:430px;letter-spacing:-.01em}
.ph{position:absolute;left:598px;top:58px;width:360px;padding:12px;background:#0c0a09;border-radius:52px;box-shadow:0 0 0 2px #44403c inset}
.ph img{display:block;width:100%%;border-radius:40px}
</style><body>
<div class=brand><img src='%(icon)s'>Taskdesk</div>
<div class=h>Your agents ask.<br>You decide.</div>
<div class=s>Answer, approve and sign in for the AI agents on your own server.</div>
<div class=ph><img src='%(shot)s'></div></body>"""

def feature(raw, out):
    css = CSS % {"font": (HERE / "fonts/geist.woff2").as_uri(), "w": 1024, "h": 500}
    doc = FEATURE % {"css": css, "icon": (HERE.parent / "android/play/icon-512.png").as_uri(), "shot": pathlib.Path(raw).resolve().as_uri()}
    render(doc, out, 1024, 500)
    print(out)

def main():
    raw, out, target = sys.argv[1:4]
    if target == "feature":
        return feature(raw, out)
    spec = json.load(open(HERE / "shots.json"))
    os.makedirs(out, exist_ok=True)
    w, h = SIZES[target]
    key = "android" if target == "play" else "ios"
    for i, shot in enumerate(spec["shots"], 1):
        src = (target == "ipad" and shot.get("ipad")) or shot.get(key)
        if not src:
            continue
        title = dict(shot, **shot.get(key + "Text", {}))
        path = os.path.join(raw, src)
        if not os.path.exists(path):
            print("missing", path); continue
        dest = os.path.join(out, f"{i:02d}-{shot['id']}.png")
        render(page(target, title, path, shot.get("dark", False)), dest, w, h)
        print(dest)

if __name__ == "__main__":
    main()
