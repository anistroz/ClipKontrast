"""ClipKontrast app redesign: every screen as a mockup, from one design system. Writes <name>.html files here."""
from pathlib import Path
H = Path(__file__).parent
BR = "file:///home/user/clipkontrast/web/brand/"
VZ = "../deckviz/"

I = {  # line icons (24px grid)
 "home": '<path d="M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z"/>',
 "grid": '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
 "film": '<rect x="2" y="4" width="20" height="16" rx="2"/><path d="M2 9h20M7 4v5M12 4v5M17 4v5"/>',
 "live": '<circle cx="12" cy="12" r="2"/><path d="M16.2 7.8a6 6 0 0 1 0 8.4M7.8 16.2a6 6 0 0 1 0-8.4M19 5a10 10 0 0 1 0 14M5 19A10 10 0 0 1 5 5"/>',
 "coin": '<circle cx="12" cy="12" r="9"/><path d="M15 9.5c-.6-1-1.7-1.5-3-1.5-1.7 0-3 .9-3 2.2 0 3 6 1.6 6 4.6 0 1.3-1.4 2.2-3 2.2-1.4 0-2.5-.6-3-1.6M12 6v2M12 16v2"/>',
 "folder": '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
 "plus": '<path d="M12 5v14M5 12h14"/>',
 "search": '<circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/>',
 "bell": '<path d="M6 8a6 6 0 0 1 12 0c0 7 3 8 3 8H3s3-1 3-8M10.3 21a1.9 1.9 0 0 0 3.4 0"/>',
 "link": '<path d="M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.7 1.7M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.7-1.7"/>',
 "spark": '<path d="M12 3l1.9 5.6L19.5 10l-5.6 1.9L12 17.5l-1.9-5.6L4.5 10l5.6-1.4z"/>',
 "sliders": '<path d="M4 7h10M4 17h6M18 7h2M14 17h6"/><circle cx="16" cy="7" r="2"/><circle cx="12" cy="17" r="2"/>',
 "upload": '<path d="M12 15V3M7 8l5-5 5 5M4 15v4a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-4"/>',
 "down": '<path d="M12 3v12M7 10l5 5 5-5M4 21h16"/>',
 "cut": '<circle cx="6" cy="6" r="3"/><circle cx="6" cy="18" r="3"/><path d="M20 4 8.1 15.9M14.5 14.5 20 20M8.1 8.1 12 12"/>',
 "x": '<path d="M6 6l12 12M18 6 6 18"/>',
 "arrow": '<path d="M5 12h14M13 6l6 6-6 6"/>',
 "back": '<path d="M19 12H5M11 6l-6 6 6 6"/>',
 "check": '<path d="M5 12.5l4.5 4.5L19 7"/>',
 "chev": '<path d="m9 6 6 6-6 6"/>',
 "chevd": '<path d="m6 9 6 6 6-6"/>',
 "play": '<path d="M7 4.5v15l13-7.5z"/>',
 "copy": '<rect x="8" y="8" width="13" height="13" rx="2"/><path d="M16 8V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h3"/>',
 "send": '<path d="M22 2 11 13M22 2l-7 20-4-9-9-4z"/>',
 "trash": '<path d="M3 6h18M8 6V4h8v2M6 6l1 14h10l1-14"/>',
 "more": '<circle cx="5" cy="12" r="1.3"/><circle cx="12" cy="12" r="1.3"/><circle cx="19" cy="12" r="1.3"/>',
 "gear": '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/>',
 "key": '<circle cx="7.5" cy="15.5" r="4.5"/><path d="m10.7 12.3 9.3-9.3M17 6l3 3M14 9l2 2"/>',
 "plug": '<path d="M9 2v6M15 2v6M6 8h12v4a6 6 0 0 1-12 0zM12 18v4"/>',
 "drive": '<path d="M22 12H2M5.5 5h13L22 12v6a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2v-6z"/><path d="M6 16h.01M10 16h.01"/>',
 "music": '<path d="M9 18V5l12-2v13"/><circle cx="6" cy="18" r="3"/><circle cx="18" cy="16" r="3"/>',
 "type": '<path d="M4 7V4h16v3M9 20h6M12 4v16"/>',
 "image": '<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="9" cy="9" r="2"/><path d="m21 15-5-5L5 21"/>',
 "clock": '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
 "rec": '<circle cx="12" cy="12" r="5" fill="currentColor"/>',
 "yt": '<rect x="2" y="5" width="20" height="14" rx="4"/><path d="m10 9 5 3-5 3z"/>',
 "ig": '<rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><path d="M17.5 6.5h.01"/>',
 "xlogo": '<path d="M4 4l16 16M20 4 4 20"/>',
 "eye": '<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
 "filter": '<path d="M3 5h18l-7 8v6l-4 2v-8z"/>',
 "sort": '<path d="M7 4v16M3 16l4 4 4-4M17 20V4M13 8l4-4 4 4"/>',
 "wand": '<path d="M15 4V2M15 16v-2M8 9h2M20 9h2M17.8 11.8 19 13M17.8 6.2 19 5M3 21l9-9M12.2 6.2 11 5"/>',
 "user": '<circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/>',
 "help": '<circle cx="12" cy="12" r="9"/><path d="M9.5 9a2.5 2.5 0 0 1 5 .5c0 1.7-2.5 2-2.5 3.5M12 17h.01"/>',
 "flag": '<path d="M4 22V4M4 4h13l-2 4 2 4H4"/>',
 "refresh": '<path d="M21 12a9 9 0 1 1-3-6.7L21 8M21 3v5h-5"/>',
}


def ic(name, size=18, extra=""):
    fill = ' fill="currentColor" stroke="none"' if name in ("play",) else ""
    return f'<svg viewBox="0 0 24 24" width="{size}" height="{size}" style="width:{size}px;height:{size}px"{fill}{extra}>{I[name]}</svg>'


CSS = """
:root{--bg:#0E0D0C;--panel:#141312;--raise:#1A1817;--hover:#211E1C;--line:#242120;--line2:#2E2A28;--text:#EDE9E5;--dim:#9A928B;--faint:#6B645E;--lime:#C6F432;--ink:#1A2100;--red:#FF6B5E;--green:#3DDC84}
*{box-sizing:border-box}body{margin:0;font-family:Geist,system-ui,sans-serif;-webkit-font-smoothing:antialiased;background:var(--bg);color:var(--text);font-size:13.5px}
svg{stroke:currentColor;fill:none;stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round;flex:none}
.app{width:1600px;height:1000px;display:grid;grid-template-columns:232px 1fr;overflow:hidden;position:relative}
.side{border-right:1px solid var(--line);display:flex;flex-direction:column;padding:18px 12px}
.brand{display:flex;align-items:center;gap:9px;padding:2px 8px 18px}.brand img{width:26px;height:26px}.brand b{font-size:15px;font-weight:600;letter-spacing:-.2px}
.new{display:flex;align-items:center;justify-content:center;gap:8px;height:38px;border-radius:10px;background:var(--text);color:#111;font-weight:600;margin:0 4px 18px}
.nav a{display:flex;align-items:center;gap:11px;height:36px;padding:0 10px;border-radius:8px;color:var(--dim);font-weight:500}
.nav a.on{background:var(--raise);color:var(--text)}.nav a .n{margin-left:auto;font-size:12px;color:var(--faint)}.nav a .dot{margin-left:auto;width:7px;height:7px;border-radius:50%;background:var(--lime)}
.sec{font-size:11.5px;color:var(--faint);padding:20px 10px 8px;font-weight:500}
.cr{display:flex;align-items:center;gap:10px;height:34px;padding:0 10px;border-radius:8px;color:var(--dim)}.cr.on{background:var(--raise);color:var(--text)}
.av{width:22px;height:22px;border-radius:50%;background:#2A2522;display:grid;place-items:center;font-size:10.5px;font-weight:600;color:var(--text);overflow:hidden;flex:none}.av img{width:100%;height:100%;object-fit:cover}
.livet{margin-left:auto;font-size:10.5px;font-weight:600;color:var(--red);display:flex;align-items:center;gap:5px}.livet i{width:6px;height:6px;border-radius:50%;background:var(--red)}
.grow{flex:1}
.me{display:flex;align-items:center;gap:10px;padding:10px;border-radius:10px;border:1px solid var(--line)}
.me .av{width:30px;height:30px;font-size:12px;background:#3A4A12;color:var(--lime)}.me b{display:block;font-size:13px;font-weight:600}.me span{display:block;font-size:11.5px;color:var(--faint)}
.me .ai{margin-left:auto;display:flex;align-items:center;gap:5px;font-size:11px;color:var(--dim)}.me .ai i{width:6px;height:6px;border-radius:50%;background:var(--green)}
.main{overflow:hidden;display:flex;flex-direction:column}
.top{height:60px;display:flex;align-items:center;gap:12px;padding:0 36px;border-bottom:1px solid var(--line);flex:none}
.top h1{font-size:15px;font-weight:600;margin:0;display:flex;align-items:center;gap:8px}.top h1 .crumb{color:var(--faint);font-weight:500}
.search{margin-left:auto;width:300px;height:36px;border-radius:9px;background:var(--panel);border:1px solid var(--line);display:flex;align-items:center;gap:9px;padding:0 12px;color:var(--faint);font-size:13px}
.search kbd{margin-left:auto;font-family:"Geist Mono";font-size:11px;color:var(--faint);border:1px solid var(--line2);border-radius:5px;padding:1px 6px}
.ib{width:36px;height:36px;border-radius:9px;border:1px solid var(--line);display:grid;place-items:center;color:var(--dim);position:relative;flex:none}.ib .bd{position:absolute;right:8px;top:8px;width:7px;height:7px;border-radius:50%;background:var(--lime);box-shadow:0 0 0 2px var(--bg)}
.body{padding:40px 36px 0;overflow:hidden;flex:1}.wrap{max-width:1180px;margin:0 auto}
.btn{height:36px;display:inline-flex;align-items:center;gap:8px;padding:0 14px;border-radius:9px;border:1px solid var(--line2);font-weight:600;color:var(--text);background:transparent;white-space:nowrap}
.btn.p{background:var(--lime);color:var(--ink);border-color:var(--lime)}.btn.w{background:var(--text);color:#111;border-color:var(--text)}.btn.g{border-color:transparent;color:var(--dim)}.btn.sm{height:30px;padding:0 10px;font-size:12.5px;border-radius:8px}
.card{background:var(--panel);border:1px solid var(--line);border-radius:14px}
.row{display:flex;align-items:center;justify-content:space-between;margin:36px 0 14px}.row h2{font-size:15px;font-weight:600;margin:0}.row a{font-size:13px;color:var(--dim)}
.tabs{display:flex;gap:4px}.tabs span{font-size:12.5px;color:var(--faint);padding:5px 10px;border-radius:7px;font-weight:500}.tabs span.on{color:var(--text);background:var(--raise)}
.h1{font-size:28px;font-weight:600;letter-spacing:-.6px;margin:0}.h1 span{color:var(--dim);font-weight:500}
.sub{color:var(--dim);margin:6px 0 0;font-size:14px}
.clips{display:grid;gap:16px}
.clip .pic{position:relative;aspect-ratio:9/16;border-radius:12px;overflow:hidden;background:#1C1A19}.clip .pic img{width:100%;height:100%;object-fit:cover;display:block}
.sc{position:absolute;left:8px;top:8px;font-size:11px;font-weight:600;background:rgba(14,13,12,.72);color:var(--text);border-radius:6px;padding:3px 6px;display:flex;align-items:center;gap:4px}.sc i{width:6px;height:6px;border-radius:50%;background:var(--lime)}
.du{position:absolute;right:8px;bottom:8px;font-size:11px;font-family:"Geist Mono";background:rgba(14,13,12,.72);border-radius:5px;padding:2px 6px}
.posted{position:absolute;right:8px;top:8px;display:flex;gap:3px}.posted span{width:20px;height:20px;border-radius:6px;background:rgba(14,13,12,.72);display:grid;place-items:center}
.clip h3{font-size:13px;font-weight:500;line-height:1.35;margin:10px 0 0;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}.clip p{font-size:12px;color:var(--faint);margin:4px 0 0}
.chk{position:absolute;left:8px;top:8px;width:20px;height:20px;border-radius:6px;background:var(--lime);color:var(--ink);display:grid;place-items:center}
.clip.sel .pic{outline:2px solid var(--lime);outline-offset:2px}
.pill{display:inline-flex;align-items:center;gap:6px;height:24px;padding:0 9px;border-radius:999px;background:var(--raise);font-size:12px;color:var(--dim);font-weight:500}
.pill.l{background:rgba(198,244,50,.12);color:var(--lime)}.pill.r{background:rgba(255,107,94,.12);color:var(--red)}.pill.gr{background:rgba(61,220,132,.12);color:var(--green)}
.field{height:42px;border-radius:10px;background:var(--bg);border:1px solid var(--line2);display:flex;align-items:center;gap:10px;padding:0 12px;color:var(--faint)}
.field .v{color:var(--text)}
.lab{font-size:12.5px;color:var(--dim);margin:0 0 7px;font-weight:500}
.tog{width:34px;height:20px;border-radius:999px;background:var(--line2);position:relative;flex:none}.tog:after{content:"";position:absolute;left:3px;top:3px;width:14px;height:14px;border-radius:50%;background:var(--dim)}
.tog.on{background:var(--lime)}.tog.on:after{left:17px;background:var(--ink)}
.list .it{display:flex;align-items:center;gap:14px;padding:14px 16px;border-top:1px solid var(--line)}.list .it:first-child{border-top:0}
.it b{font-weight:500}.it small{display:block;color:var(--faint);font-size:12px;margin-top:3px}
.mono{font-family:"Geist Mono"}
.scrim{position:absolute;inset:0;background:rgba(8,7,6,.62);backdrop-filter:blur(3px);z-index:20}
.modal{position:absolute;z-index:21;background:var(--panel);border:1px solid var(--line2);border-radius:16px;box-shadow:0 30px 80px rgba(0,0,0,.6)}
.bar{height:4px;border-radius:2px;background:var(--line2);overflow:hidden}.bar i{display:block;height:100%;background:var(--lime);border-radius:2px}
"""

NAV = [("home", "Home", ""), ("grid", "Clips", '<span class="n">96</span>'), ("film", "Studio", ""), ("live", "Live", ""), ("coin", "Earn", '<span class="dot"></span>'), ("folder", "Library", "")]


def side(on="Home", creator=None):
    nav = "".join(f'<a class="{"on" if l == on else ""}">{ic(i)}{l}{x}</a>' for i, l, x in NAV)
    crs = [("IShowSpeed", f'<img src="{BR}creator-jonathan.jpg">', ""), ("Mizo Plays", f'<img src="{BR}creator-mizo.jpg">', ""),
           ("Snax Gaming", "S", '<span class="livet"><i></i>Live</span>')]
    c = "".join(f'<div class="cr {"on" if n == creator else ""}"><span class="av">{a}</span>{n}{x}</div>' for n, a, x in crs)
    return f"""<aside class="side"><div class="brand"><img src="{BR}favicon.svg"><b>ClipKontrast</b></div>
<div class="new">{ic("plus",16)}New clips</div><nav class="nav">{nav}</nav><div class="sec">Creators</div>{c}
<div class="cr" style="color:var(--faint)"><span class="av" style="background:none;border:1px dashed var(--line2)">{ic("plus",12)}</span>Add creator</div>
<div class="grow"></div><div class="me"><span class="av">A</span><div><b>Aniket</b><span>Settings</span></div><span class="ai"><i></i>Gemini</span></div></aside>"""


def top(title, right="", crumb=""):
    c = f'<span class="crumb">{crumb}</span>{ic("chev",14)}' if crumb else ""
    return f"""<div class="top"><h1>{c}{title}</h1>{right}<div class="search">{ic("search")}Search clips, creators, videos<kbd>Ctrl K</kbd></div>
<div class="ib">{ic("bell")}<span class="bd"></span></div></div>"""


def page(name, on, title, body, extra="", creator=None, crumb="", right=""):
    html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><link href="https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600;700&family=Geist+Mono:wght@500&display=swap" rel="stylesheet">
<style>{CSS}</style></head><body><div class="app">{side(on, creator)}<main class="main">{top(title, right, crumb)}<div class="body"><div class="wrap">{body}</div></div></main>{extra}</div></body></html>"""
    (H / f"{name}.html").write_text(html)


CL = [("clip-hype", 93, "0:27", "GTA 6 scariest alien encounter", "SlayyPop · 2h ago", "yt"),
      ("clip-bounce", 91, "0:16", "Got attacked by a secret dolphin", "SlayyPop · 2h ago", ""),
      ("clip-clean", 95, "0:42", "Finding secret cash guarded by a talking parrot", "SlayyPop · 2h ago", "yt ig"),
      ("clip-jonathan", 94, "0:40", "He opened the Jonathan box", "Jonathan Gaming · 5h ago", ""),
      ("clip-efootball", 90, "0:32", "This insane bridge jump totally backfired", "SlayyPop · 5h ago", "ig"),
      ("clip-hype", 90, "0:29", "This happens every time in India", "Snax Gaming · Yesterday", ""),
      ("clip-clean", 88, "0:35", "Chat lost it when he found the secret door", "IShowSpeed · Yesterday", "yt"),
      ("clip-bounce", 87, "0:21", "The funniest fail of the whole stream", "IShowSpeed · Yesterday", ""),
      ("clip-jonathan", 86, "0:44", "Unboxing went completely wrong", "Jonathan Gaming · 2d ago", "yt ig"),
      ("clip-efootball", 85, "0:30", "Sunil Chhetri reacts to the final goal", "Jonathan Gaming · 2d ago", ""),
      ("clip-hype", 84, "0:26", "The moment the whole lobby went silent", "Mizo Plays · 3d ago", ""),
      ("clip-clean", 82, "0:38", "Nobody expected this ending", "Mizo Plays · 3d ago", "x")]


def clip(c, sel=False, check=False, hover=False):
    img, sc, du, t, m, posted = c
    p = "".join(f'<span>{ic({"yt":"yt","ig":"ig","x":"xlogo"}[k],12)}</span>' for k in posted.split()) if posted else ""
    over = (f'<div style="position:absolute;inset:0;background:rgba(10,9,8,.45)"></div><div style="position:absolute;left:8px;right:8px;bottom:8px;display:grid;grid-template-columns:1fr 1fr;gap:6px">'
            f'<span class="btn sm p" style="justify-content:center">{ic("cut",14)}Edit</span><span class="btn sm w" style="justify-content:center">{ic("down",14)}Save</span></div>') if hover else f'<span class="du">{du}</span>'
    ck = f'<span class="chk">{ic("check",13)}</span>' if check else f'<span class="sc"><i></i>{sc}</span>'
    return f'<div class="clip {"sel" if sel else ""}"><div class="pic"><img src="{VZ}{img}.jpg">{ck}{f"<span class=posted>{p}</span>" if p else ""}{over}</div><h3>{t}</h3><p>{m}</p></div>'


# ------------------------------------------------------------------ 01 Home
create = f"""<div class="card" style="border-radius:16px;padding:8px;margin-top:22px">
<div style="display:flex;align-items:center;gap:12px;height:56px;padding:0 10px 0 16px">{ic("link")}<span style="font-size:15px;color:var(--faint);flex:1">Paste a YouTube, Twitch or Kick link</span><span class="btn p" style="height:40px">{ic("spark",16)}Make clips</span></div>
<div style="display:flex;align-items:center;gap:6px;padding:6px 8px 4px;border-top:1px solid var(--line);margin-top:4px"><span class="btn sm g" style="background:var(--raise);color:var(--dim)">{ic("sliders",15)}<b style="color:var(--text);font-weight:500">Bounce</b> captions · <b style="color:var(--text);font-weight:500">Facecam top</b></span><span class="grow"></span>
<span class="btn sm g">{ic("upload",15)}Upload a file</span><span class="btn sm g">{ic("live",15)}Clip a live stream</span></div></div>"""
making = f"""<div class="card" style="display:flex;align-items:center;gap:14px;padding:12px 14px;border-radius:12px"><span style="width:64px;height:36px;border-radius:6px;overflow:hidden"><img src="{VZ}clip-efootball.jpg" style="width:100%;height:100%;object-fit:cover"></span>
<div><b style="font-weight:500">PMGC 2026 Watchparty · The Gauntlet Day 1</b><small style="display:block;color:var(--faint);font-size:12px;margin-top:2px">Finding the best moments · 4 of 7 clips ready</small></div><span class="bar" style="flex:1;max-width:260px;margin-left:auto"><i style="width:62%"></i></span><span class="mono" style="font-size:12px;color:var(--dim);width:36px;text-align:right">62%</span></div>"""
earn = f"""<div class="card" style="display:flex;align-items:center;gap:16px;padding:14px 16px;margin-top:36px"><span style="width:48px;height:48px;border-radius:10px;overflow:hidden"><img src="{VZ}camp-card.jpg" style="width:100%;height:100%;object-fit:cover"></span>
<div><b style="font-size:14px;font-weight:600">GTA 6 Launch × Mizo Plays</b><small style="display:block;font-size:12.5px;color:var(--dim);margin-top:3px"><span style="color:var(--lime)">₹30 per 1,000 views</span> · ₹1.1 L left · 4 days to go</small></div><span class="btn" style="margin-left:auto">Send a clip{ic("arrow",15)}</span><span style="color:var(--faint)">{ic("x",16)}</span></div>"""
home_body = f"""<h2 class="h1">Good evening, Aniket. <span>What are we clipping?</span></h2>{create}
<div class="row"><h2>Making now</h2></div>{making}
<div class="row"><div style="display:flex;align-items:center;gap:16px"><h2>Recent clips</h2><div class="tabs"><span class="on">All</span><span>Not posted</span><span>Posted</span></div></div><a>View all</a></div>
<div class="clips" style="grid-template-columns:repeat(6,1fr)">{"".join(clip(c, hover=(i == 1)) for i, c in enumerate(CL[:6]))}</div>{earn}"""
page("01-home", "Home", "Home", home_body)

# ------------------------------------------------------------------ 02 Home, caption & layout options open
opts = f"""<div class="modal" style="left:340px;top:268px;width:520px;padding:18px">
<div class="lab">Captions</div><div style="display:grid;grid-template-columns:repeat(4,1fr);gap:8px">
{"".join(f'<div style="height:64px;border-radius:10px;background:var(--bg);border:1px solid {"var(--lime)" if n=="Bounce" else "var(--line2)"};display:grid;place-items:center;font-weight:800;font-size:15px;{s}">{n}</div>' for n,s in [("Bounce","color:#fff;text-shadow:0 2px 0 #000"),("Hype","color:var(--lime)"),("Clean","color:#fff;font-weight:600"),("Box","background:#fff;color:#111")])}</div>
<div class="lab" style="margin-top:16px">Layout</div><div style="display:grid;grid-template-columns:repeat(4,1fr);gap:8px">
{"".join(f'<div style="border-radius:10px;border:1px solid {"var(--lime)" if n=="Facecam top" else "var(--line2)"};padding:8px;text-align:center;font-size:12px;color:var(--dim)"><div style="height:52px;width:30px;margin:0 auto 6px;border-radius:4px;background:{b}"></div>{n}</div>' for n,b in [("Facecam top","linear-gradient(#5A4719 0 38%,#2c5287 38%)"),("Blurred fill","linear-gradient(#333 0 25%,#2c5287 25% 75%,#333 75%)"),("Fill screen","#2c5287"),("Split","linear-gradient(#2c5287 0 50%,#5a3fa0 50%)")])}</div>
<div class="list" style="margin-top:14px;border-top:1px solid var(--line)">
<div class="it" style="padding:12px 2px">{ic("type",16)}<div><b>Big text on the clip</b><small>The AI writes a hook for every clip</small></div><span class="tog on" style="margin-left:auto"></span></div>
<div class="it" style="padding:12px 2px">{ic("wand",16)}<div><b>Cut silences and filler words</b><small>Tighter clips, same moment</small></div><span class="tog on" style="margin-left:auto"></span></div>
<div class="it" style="padding:12px 2px">{ic("user",16)}<div><b>Your @handle on clips</b><small>@an1stroz, bottom right</small></div><span class="tog" style="margin-left:auto"></span></div></div>
<div style="display:flex;justify-content:flex-end;gap:8px;margin-top:10px"><span class="btn g">Reset</span><span class="btn w">Done</span></div></div>"""
page("02-home-options", "Home", "Home", home_body, extra=opts)

# ------------------------------------------------------------------ 03 Clips library
clips_body = f"""<div style="display:flex;align-items:flex-end;justify-content:space-between"><div><h2 class="h1">Clips</h2><p class="sub">96 clips from 18 videos</p></div>
<div style="display:flex;gap:8px"><span class="btn">{ic("filter",15)}All creators{ic("chevd",14)}</span><span class="btn">{ic("sort",15)}Best first{ic("chevd",14)}</span></div></div>
<div style="display:flex;align-items:center;justify-content:space-between;margin:24px 0 16px"><div class="tabs"><span class="on">All · 96</span><span>Not posted · 71</span><span>Posted · 25</span><span>In a campaign · 6</span></div>
<div style="display:flex;align-items:center;gap:8px;background:var(--raise);border-radius:10px;padding:5px 6px 5px 12px"><b style="font-weight:500">3 selected</b><span class="btn sm g">{ic("down",14)}Download</span><span class="btn sm g">{ic("send",14)}Post</span><span class="btn sm g">{ic("trash",14)}Delete</span><span class="btn sm w">{ic("wand",14)}Hype Edit</span></div></div>
<div class="clips" style="grid-template-columns:repeat(6,1fr)">{"".join(clip(c, sel=i in (0,2,3), check=i in (0,2,3)) for i, c in enumerate(CL[:12]))}</div>"""
page("03-clips", "Clips", "Clips", clips_body)

# ------------------------------------------------------------------ 04 Clip details
plat = lambda i, n, s, on: f'<div class="it">{ic(i,18)}<div><b>{n}</b><small>{s}</small></div><span class="tog {"on" if on else ""}" style="margin-left:auto"></span></div>'
detail = f"""<div class="scrim"></div><div class="modal" style="left:200px;top:60px;width:1200px;height:880px;display:grid;grid-template-columns:420px 1fr;overflow:hidden">
<div style="background:#080706;display:flex;flex-direction:column;align-items:center;justify-content:center;padding:28px;position:relative"><div style="width:336px;height:597px;border-radius:14px;overflow:hidden;position:relative"><img src="{VZ}clip-clean.jpg" style="width:100%;height:100%;object-fit:cover"><div style="position:absolute;inset:0;display:grid;place-items:center"><span style="width:58px;height:58px;border-radius:50%;background:rgba(237,233,229,.92);color:#111;display:grid;place-items:center">{ic("play",22)}</span></div></div>
<div style="width:336px;margin-top:16px"><div class="bar"><i style="width:34%"></i></div><div style="display:flex;justify-content:space-between;margin-top:8px;font-size:12px;color:var(--faint)" class="mono"><span>0:14</span><span>0:42</span></div></div></div>
<div style="padding:28px 32px;display:flex;flex-direction:column;overflow:hidden">
<div style="display:flex;align-items:flex-start;gap:12px"><div style="flex:1"><div style="display:flex;gap:6px;margin-bottom:10px"><span class="pill l">{ic("spark",12)}Score 95</span><span class="pill">0:42</span><span class="pill">SlayyPop · GTA 6 is full of weird secrets</span></div>
<h2 style="font-size:22px;font-weight:600;letter-spacing:-.4px;margin:0;line-height:1.25">Finding secret cash guarded by a talking parrot</h2></div><span class="ib">{ic("more")}</span><span class="ib">{ic("x")}</span></div>
<p style="color:var(--dim);margin:12px 0 0;line-height:1.5">Why the AI picked it: the loudest reaction of the stream, and chat went off for 20 seconds after.</p>
<div style="display:flex;gap:8px;margin-top:20px"><span class="btn p">{ic("cut",15)}Edit</span><span class="btn">{ic("film",15)}Open in Studio</span><span class="btn">{ic("down",15)}Download</span><span class="btn">{ic("coin",15)}Send to campaign</span></div>
<div style="height:1px;background:var(--line);margin:24px 0"></div>
<div class="lab">Title</div><div class="field" style="height:auto;min-height:42px"><span class="v">GTA 6 Talking Parrot Secret Money #GTA6 #ViceCity</span></div>
<div class="lab" style="margin-top:14px">Description and hashtags</div><div class="field" style="height:84px;align-items:flex-start;padding-top:11px"><span class="v" style="line-height:1.5">This parrot is guarding cash in GTA 6 and nobody noticed 🦜💰 #gta6 #gaming #shorts #viceCity</span></div>
<div style="display:flex;align-items:center;justify-content:space-between;margin:22px 0 4px"><div class="lab" style="margin:0">Post to</div><span style="font-size:12.5px;color:var(--dim)">Manage accounts</span></div>
<div class="card list">{plat("yt","YouTube Shorts","@slayypop.clips · posted 2h ago",True)}{plat("ig","Instagram Reels","@slayypop · posted 1h ago",True)}{plat("xlogo","X","Not connected",False)}</div>
<div class="grow"></div><div style="display:flex;justify-content:flex-end;gap:8px;margin-top:16px"><span class="btn g">{ic("copy",15)}Copy post text</span><span class="btn w">{ic("send",15)}Post now</span></div></div></div>"""
page("04-clip-details", "Clips", "Clips", clips_body, extra=detail)

# ------------------------------------------------------------------ 05 One video (the source and its clips)
vid_body = f"""<div style="display:grid;grid-template-columns:380px 1fr;gap:28px;align-items:start">
<div><div style="aspect-ratio:16/9;border-radius:12px;overflow:hidden;position:relative"><img src="{VZ}clip-efootball.jpg" style="width:100%;height:100%;object-fit:cover;object-position:50% 30%"><span class="du">3:42:10</span></div>
<h2 style="font-size:19px;font-weight:600;letter-spacing:-.3px;margin:16px 0 0;line-height:1.3">PMGC 2026 Watchparty · The Gauntlet Day 1</h2><p class="sub" style="font-size:13px">Snax Gaming · YouTube · added 40 min ago</p>
<div class="card" style="padding:16px;margin-top:18px"><div style="display:flex;justify-content:space-between;align-items:center"><b style="font-weight:500">Finding the best moments</b><span class="mono" style="font-size:12px;color:var(--dim)">62%</span></div><div class="bar" style="margin-top:10px"><i style="width:62%"></i></div>
<div style="margin-top:14px;display:grid;gap:9px;font-size:12.5px">{"".join(f'<div style="display:flex;align-items:center;gap:9px;color:{c}">{ic(i,15)}{t}</div>' for i,t,c in [("check","Downloaded","var(--dim)"),("check","Captions heard (Hinglish)","var(--dim)"),("check","Chat replay read","var(--dim)"),("spark","Picking the moments · 4 of 7 clips ready","var(--text)"),("clock","Making the clips","var(--faint)")])}</div>
<div style="display:flex;gap:8px;margin-top:16px"><span class="btn sm">Stop</span><span class="btn sm g">{ic("sliders",14)}Settings used</span></div></div></div>
<div><div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:14px"><h2 style="font-size:15px;font-weight:600;margin:0">Clips from this video</h2><div style="display:flex;gap:8px"><span class="btn sm">{ic("plus",14)}Clip a moment by hand</span><span class="btn sm w">{ic("down",14)}Download all</span></div></div>
<div class="clips" style="grid-template-columns:repeat(4,1fr)">{"".join(clip(c) for c in CL[:4])}{"".join(f'<div class="clip"><div class="pic" style="background:linear-gradient(110deg,#1A1817 30%,#242120 50%,#1A1817 70%)"></div><h3 style="color:var(--faint)">Making clip {n} of 7…</h3><p>&nbsp;</p></div>' for n in (5,6,7))}</div></div></div>"""
page("05-video", "Clips", "PMGC 2026 Watchparty", vid_body, crumb="Clips")

# ------------------------------------------------------------------ 06 Live
live_body = f"""<div style="display:flex;align-items:flex-end;justify-content:space-between"><div><h2 class="h1">Live</h2><p class="sub">Clip streams while they happen. The best moments become clips on their own.</p></div><span class="btn">{ic("plus",15)}Watch a channel</span></div>
<div class="card" style="margin-top:24px;display:grid;grid-template-columns:560px 1fr;overflow:hidden">
<div style="position:relative;aspect-ratio:16/9;background:#000"><img src="{VZ}clip-hype.jpg" style="width:100%;height:100%;object-fit:cover;object-position:50% 20%;opacity:.9"><span class="pill r" style="position:absolute;left:12px;top:12px;background:rgba(14,13,12,.8)">{ic("rec",10)}Recording · 1:12:40</span></div>
<div style="padding:22px 24px;display:flex;flex-direction:column"><div style="display:flex;align-items:center;gap:10px"><span class="av" style="width:34px;height:34px;font-size:13px">S</span><div><b style="font-size:15px;font-weight:600">Snax Gaming</b><small style="display:block;color:var(--faint);font-size:12px">BGMI scrims with the squad · 12.4K watching</small></div></div>
<div class="lab" style="margin-top:22px">Clip what just happened</div><div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:8px"><span class="btn" style="justify-content:center;height:46px">Last 30 s</span><span class="btn p" style="justify-content:center;height:46px">Last 60 s</span><span class="btn" style="justify-content:center;height:46px">Last 2 min</span></div>
<div class="list" style="margin-top:16px;border-top:1px solid var(--line)"><div class="it" style="padding:12px 2px">{ic("spark",16)}<div><b>Auto-clip the best moments</b><small>4 clips so far · chat spikes and loud reactions</small></div><span class="tog on" style="margin-left:auto"></span></div></div>
<div class="grow"></div><div style="display:flex;gap:8px"><span class="btn">Stop recording</span><span class="btn g">{ic("gear",15)}Live settings</span></div></div></div>
<div class="row"><h2>Clips from this stream</h2><a>4 clips</a></div><div class="clips" style="grid-template-columns:repeat(6,1fr)">{"".join(clip(c) for c in CL[4:8])}</div>
<div class="row"><h2>Channels you watch</h2></div><div class="card list">{"".join(f'<div class="it"><span class="av" style="width:30px;height:30px">{a}</span><div><b>{n}</b><small>{s}</small></div><span class="pill {p}" style="margin-left:auto">{t}</span></div>' for n,a,s,p,t in [("Snax Gaming","S","Records when live · Hinglish captions","r","Live now"),("IShowSpeed",f'<img src="{BR}creator-jonathan.jpg">',"Records when live","","Offline · last live 6h ago")])}</div>"""
page("06-live", "Live", "Live", live_body)

# ------------------------------------------------------------------ 07 Creator
cr_body = f"""<div style="display:flex;align-items:center;gap:18px"><span class="av" style="width:64px;height:64px"><img src="{BR}creator-mizo.jpg"></span><div><h2 class="h1" style="font-size:26px">Mizo Plays</h2><p class="sub" style="margin-top:4px">youtube.com/@MizoPlays · 2 videos a day · Hinglish</p></div>
<div style="margin-left:auto;display:flex;gap:8px"><span class="btn">{ic("gear",15)}Settings</span><span class="btn w">{ic("spark",15)}Clip the latest video</span></div></div>
<div style="display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-top:26px">{"".join(f'<div class="card" style="padding:16px"><div style="font-size:12px;color:var(--faint)">{k}</div><div style="font-size:24px;font-weight:600;letter-spacing:-.5px;margin-top:6px">{v}</div><div style="font-size:12px;color:var(--dim);margin-top:4px">{s}</div></div>' for k,v,s in [("Clips made","142","from 31 videos"),("Posted","58","YouTube and Instagram"),("Views on posted clips","4.8M","last 30 days"),("New videos","On","clipped as they come out")])}</div>
<div style="display:flex;align-items:center;justify-content:space-between;margin:30px 0 14px"><div class="tabs"><span class="on">Clips</span><span>Videos</span><span>Activity</span></div><span class="btn sm">{ic("sort",14)}Newest first{ic("chevd",13)}</span></div>
<div class="clips" style="grid-template-columns:repeat(6,1fr)">{"".join(clip(c) for c in CL[6:12])}</div>"""
page("07-creator", "", "Mizo Plays", cr_body, creator="Mizo Plays", crumb="Creators")

# ------------------------------------------------------------------ 08 Earn
earn_body = f"""<div style="display:flex;align-items:flex-end;justify-content:space-between"><div><h2 class="h1">Earn</h2><p class="sub">Post clips for paid campaigns and get paid for every 1,000 views, straight to UPI.</p></div><span class="btn">My earnings on clipkontrast.com{ic("arrow",15)}</span></div>
<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-top:24px">{"".join(f'<div class="card" style="padding:16px"><div style="font-size:12px;color:var(--faint)">{k}</div><div style="font-size:24px;font-weight:600;letter-spacing:-.5px;margin-top:6px;{c}">{v}</div><div style="font-size:12px;color:var(--dim);margin-top:4px">{s}</div></div>' for k,v,s,c in [("On its way to you","₹2,340","paid from 10 Dec","color:var(--lime)"),("Views counted","1.2 L","on 9 clips this week",""),("Your level","Bronze","2 badges to Silver","")])}</div>
<div class="row"><h2>Live campaigns</h2></div>
<div class="card" style="display:grid;grid-template-columns:380px 1fr;overflow:hidden"><div style="position:relative"><img src="{VZ}camp-card.jpg" style="width:100%;height:100%;object-fit:cover;object-position:50% 0"></div>
<div style="padding:22px 24px"><div style="display:flex;gap:6px"><span class="pill gr">● Live</span><span class="pill">Gaming</span><span class="pill">4 days left</span></div>
<h3 style="font-size:20px;font-weight:600;letter-spacing:-.3px;margin:12px 0 0">GTA 6 Launch × Mizo Plays</h3><p class="sub" style="font-size:13px">Clip GTA 6 launch streams. Paid per 1,000 views, straight to UPI.</p>
<div class="card" style="background:rgba(198,244,50,.07);border-color:rgba(198,244,50,.3);padding:12px 14px;margin-top:14px;font-size:13px">{ic("flag",14)} <b style="color:var(--lime);font-weight:600">Update:</b> Extended by 5 days because of the very high number of clips. Payouts start on 10 December.</div>
<div style="display:flex;gap:28px;margin-top:16px">{"".join(f'<div><div style="font-size:20px;font-weight:600">{v}</div><div style="font-size:12px;color:var(--faint);margin-top:2px">{k}</div></div>' for v,k in [("₹30","per 1,000 views"),("₹1.1 L","left to earn"),("1,246","clippers in")])}</div>
<div style="display:flex;gap:8px;margin-top:18px"><span class="btn p">Send a clip{ic("arrow",15)}</span><span class="btn">Streams to clip</span></div></div></div>"""
page("08-earn", "Earn", "Earn", earn_body)

# ------------------------------------------------------------------ 09 Library
lib = [("type", "Bangers", "Font · used in 3 clips"), ("type", "Montserrat Black", "Font"), ("music", "Vine boom", "Sound · 0:01"), ("music", "Bruh", "Sound · 0:02"),
       ("image", "Shocked face", "Meme · PNG"), ("film", "Reaction zoom", "Video · 0:03"), ("image", "Subscribe button", "Sticker · PNG"), ("music", "Lo-fi bed", "Music · 2:14")]
lib_body = f"""<div style="display:flex;align-items:flex-end;justify-content:space-between"><div><h2 class="h1">Library</h2><p class="sub">Your own fonts, sounds, memes and videos, ready in the editor and in Studio.</p></div><span class="btn w">{ic("upload",15)}Add files</span></div>
<div class="tabs" style="margin:24px 0 16px"><span class="on">All · 8</span><span>Fonts · 2</span><span>Sounds · 3</span><span>Memes and videos · 3</span></div>
<div style="display:grid;grid-template-columns:repeat(4,1fr);gap:12px">{"".join(f'<div class="card" style="padding:14px;display:flex;align-items:center;gap:12px"><span style="width:44px;height:44px;border-radius:10px;background:var(--raise);display:grid;place-items:center;color:var(--dim)">{ic(i,19)}</span><div style="min-width:0"><b style="font-weight:500">{n}</b><small style="display:block;color:var(--faint);font-size:12px;margin-top:2px">{s}</small></div><span style="margin-left:auto;color:var(--faint)">{ic("more",16)}</span></div>' for i,n,s in lib)}</div>
<div class="card" style="margin-top:16px;border-style:dashed;padding:34px;text-align:center;color:var(--faint)">{ic("upload",22)}<div style="margin-top:10px;color:var(--dim)">Drop files here</div><div style="font-size:12px;margin-top:4px">TTF, OTF, MP3, WAV, PNG, GIF, MP4 · up to 200 MB</div></div>"""
page("09-library", "Library", "Library", lib_body)

# ------------------------------------------------------------------ 10 Settings
srow = lambda i, t, s, r: f'<div class="it">{ic(i,18)}<div><b>{t}</b><small>{s}</small></div><span style="margin-left:auto;display:flex;align-items:center;gap:8px">{r}</span></div>'
set_body = f"""<div style="display:grid;grid-template-columns:200px 1fr;gap:36px">
<div style="display:grid;gap:2px;align-content:start">{"".join(f'<a style="display:flex;align-items:center;gap:10px;height:34px;padding:0 10px;border-radius:8px;color:{"var(--text)" if n=="AI" else "var(--dim)"};background:{"var(--raise)" if n=="AI" else "none"};font-weight:500">{ic(i,16)}{n}</a>' for i,n in [("spark","AI"),("user","Profile"),("plug","Connected accounts"),("drive","Storage"),("bell","Notifications"),("help","Help and updates")])}</div>
<div><h2 class="h1" style="font-size:24px">AI</h2><p class="sub">Which AI picks your moments and writes the titles.</p>
<div class="card list" style="margin-top:20px">{srow("spark","Gemini","Your key works · 14 clips today","<span class='pill gr'>Connected</span><span class='btn sm'>Change key</span>")}{srow("drive","Free AI on this computer","Ollama · used when Gemini is busy","<span class='tog on'></span>")}{srow("wand","AI listens to each clip","Better cuts and headings (uses your Gemini key)","<span class='tog on'></span>")}</div>
<div class="row" style="margin-top:30px"><h2>Captions</h2></div>
<div class="card list">{srow("type","Language","How the captions write Hindi",f"<span class='btn sm'>Hinglish (Roman){ic('chevd',13)}</span>")}{srow("user","Your @handle","Shown on clips when it's on","<span class='mono' style='color:var(--dim)'>@an1stroz</span><span class='tog'></span>")}</div>
<div class="row" style="margin-top:30px"><h2>Usage today</h2><a>Details</a></div>
<div class="card" style="padding:16px"><div style="display:flex;justify-content:space-between;font-size:12.5px;color:var(--dim)"><span>Gemini requests</span><span class="mono">212 / 1,500</span></div><div class="bar" style="margin-top:10px"><i style="width:14%"></i></div></div></div></div>"""
page("10-settings", "", "Settings", set_body)

# ------------------------------------------------------------------ 11 Command palette over Home
pal = f"""<div class="scrim"></div><div class="modal" style="left:530px;top:150px;width:640px;overflow:hidden">
<div style="display:flex;align-items:center;gap:12px;height:56px;padding:0 18px;border-bottom:1px solid var(--line)">{ic("search")}<span style="font-size:15px">gta parrot</span><span style="width:1px;height:20px;background:var(--lime)"></span><kbd class="mono" style="margin-left:auto;font-size:11px;color:var(--faint);border:1px solid var(--line2);border-radius:5px;padding:1px 6px">Esc</kbd></div>
<div style="padding:8px"><div style="font-size:11.5px;color:var(--faint);padding:8px 10px">Clips</div>
{"".join(f'<div style="display:flex;align-items:center;gap:12px;padding:8px 10px;border-radius:9px;{"background:var(--raise)" if k==0 else ""}"><span style="width:28px;height:50px;border-radius:5px;overflow:hidden"><img src="{VZ}{im}.jpg" style="width:100%;height:100%;object-fit:cover"></span><div><b style="font-weight:500">{t}</b><small style="display:block;color:var(--faint);font-size:12px;margin-top:2px">{m}</small></div>{"<span class=mono style=margin-left:auto;font-size:11px;color:var(--faint)>Enter</span>" if k==0 else ""}</div>' for k,(im,t,m) in enumerate([("clip-clean","Finding secret cash guarded by a talking parrot","Clip · SlayyPop · 0:42"),("clip-bounce","GTA 6 talking parrot reaction","Clip · IShowSpeed · 0:21")]))}
<div style="font-size:11.5px;color:var(--faint);padding:12px 10px 8px">Actions</div>
{"".join(f'<div style="display:flex;align-items:center;gap:12px;padding:9px 10px;border-radius:9px;color:var(--dim)">{ic(i,16)}<span style="color:var(--text)">{t}</span><span class="mono" style="margin-left:auto;font-size:11px;color:var(--faint)">{k}</span></div>' for i,t,k in [("spark","Make clips from a link","N"),("film","Open Studio","S"),("live","Clip a live stream","L"),("gear","Settings",",")])}</div></div>"""
page("11-search", "Home", "Home", home_body, extra=pal)

# ------------------------------------------------------------------ 12 Notifications and what's new
noti = f"""<div class="modal" style="left:1146px;top:66px;width:420px;overflow:hidden">
<div style="display:flex;align-items:center;justify-content:space-between;padding:14px 16px;border-bottom:1px solid var(--line)"><div class="tabs"><span class="on">Notifications</span><span>What's new</span></div><span style="font-size:12.5px;color:var(--dim)">Mark all read</span></div>
{"".join(f'<div style="display:flex;gap:12px;padding:14px 16px;border-top:1px solid var(--line)"><span style="width:32px;height:32px;border-radius:9px;background:var(--raise);display:grid;place-items:center;color:{c}">{ic(i,16)}</span><div style="flex:1"><b style="font-weight:500">{t}</b><small style="display:block;color:var(--dim);font-size:12.5px;margin-top:3px;line-height:1.45">{s}</small><small style="display:block;color:var(--faint);font-size:11.5px;margin-top:5px">{w}</small></div>{"<span style=width:7px;height:7px;border-radius:50%;background:var(--lime);margin-top:6px></span>" if u else ""}</div>' for i,t,s,w,c,u in [("check","7 clips ready","PMGC 2026 Watchparty · The Gauntlet Day 1","2 min ago","var(--lime)",1),("coin","GTA 6 × Mizo Plays: campaign update","Extended by 5 days. Payouts start on 10 December.","1 h ago","var(--lime)",1),("live","Snax Gaming is live","Recording started · auto-clips on","1 h ago","var(--red)",0),("send","Posted to YouTube Shorts","Finding secret cash guarded by a talking parrot","2 h ago","var(--dim)",0)])}
<div style="padding:12px 16px;border-top:1px solid var(--line);font-size:12.5px;color:var(--dim);text-align:center">See all</div></div>"""
page("12-notifications", "Home", "Home", home_body, extra=noti)

# ------------------------------------------------------------------ 13 First run: empty home
first_body = f"""<div style="max-width:720px;margin:80px auto 0;text-align:center"><img src="{BR}favicon.svg" style="width:52px;height:52px"><h2 class="h1" style="margin-top:22px;font-size:34px">Turn any stream into clips.</h2>
<p class="sub" style="font-size:15px;margin-top:10px">Paste a link. ClipKontrast finds the best moments, adds captions and makes them ready to post.</p>
<div class="card" style="border-radius:16px;padding:8px;margin-top:30px;text-align:left"><div style="display:flex;align-items:center;gap:12px;height:56px;padding:0 10px 0 16px">{ic("link")}<span style="font-size:15px;color:var(--faint);flex:1">Paste a YouTube, Twitch or Kick link</span><span class="btn p" style="height:40px">{ic("spark",16)}Make clips</span></div></div>
<div style="display:flex;justify-content:center;gap:8px;margin-top:14px"><span class="btn sm g">{ic("upload",14)}Upload a file</span><span class="btn sm g">{ic("live",14)}Clip a live stream</span><span class="btn sm g">{ic("film",14)}Open Studio</span></div>
<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin-top:56px;text-align:left">{"".join(f'<div class="card" style="padding:18px"><span style="color:var(--dim)">{ic(i,20)}</span><b style="display:block;margin-top:12px;font-weight:600">{t}</b><small style="display:block;color:var(--faint);font-size:12.5px;margin-top:5px;line-height:1.5">{s}</small><span style="display:inline-flex;align-items:center;gap:6px;margin-top:12px;font-size:12.5px;color:{"var(--green)" if d else "var(--text)"}">{(ic("check",14)+"Done") if d else (k+ic("arrow",14))}</span></div>' for i,t,s,k,d in [("key","Connect the AI","Free with a Gemini key. Picks better moments and writes titles.","Add a key",1),("plug","Connect YouTube and Instagram","Post clips from here, with titles and hashtags.","Connect",0),("coin","Earn with your clips","Paid campaigns: ₹30 for every 1,000 views.","See campaigns",0)])}</div></div>"""
page("13-first-run", "Home", "Home", first_body)
print("written", len(list(H.glob("[0-9][0-9]-*.html"))))
