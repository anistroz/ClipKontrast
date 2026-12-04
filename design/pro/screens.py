"""ClipKontrast Pro: mockups of every new screen, in the redesign's design system. Writes p*.html next to gen.py."""
import contextlib, io, sys
from pathlib import Path
H = Path(__file__).parent
sys.path.insert(0, str(H))
with contextlib.redirect_stdout(io.StringIO()):
    import gen  # noqa: E402  (the design system: CSS, icons, sidebar, top bar)
from gen import BR, VZ, CSS, I, ic, top, clip, CL  # noqa: E402

I.update({
    "crown": '<path d="M3 8l4.5 4L12 5l4.5 7L21 8l-2 11H5z"/>',
    "lock": '<rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
    "shield": '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/><path d="m9 12 2 2 4-4"/>',
    "monitor": '<rect x="2" y="4" width="20" height="13" rx="2"/><path d="M8 21h8M12 17v4"/>',
    "gift": '<rect x="3" y="8" width="18" height="13" rx="2"/><path d="M12 8v13M3 12h18M12 8c-1.5-3-6-3-6-.5S10 8 12 8zm0 0c1.5-3 6-3 6-.5S14 8 12 8z"/>',
    "zap": '<path d="M13 2 4 14h7l-1 8 9-12h-7z"/>',
})
PRO = '<span class="protag">PRO</span>'
EXTRA = """
.protag{display:inline-flex;align-items:center;height:17px;padding:0 6px;border-radius:5px;background:rgba(198,244,50,.14);color:var(--lime);font-size:10px;font-weight:700;letter-spacing:.4px;margin-left:6px}
.chip{display:inline-flex;align-items:center;height:30px;padding:0 11px;border-radius:8px;color:var(--dim);font-size:12.5px;font-weight:500;border:1px solid transparent}
.chip.on{background:var(--raise);border-color:var(--line2);color:var(--text)}
.chip.lk{color:var(--faint)}
.plan{border:1px solid rgba(198,244,50,.28);background:linear-gradient(180deg,rgba(198,244,50,.07),rgba(198,244,50,.02));border-radius:12px;padding:12px}
.site{width:1600px;min-height:1000px;background:var(--bg)}
.snav{height:64px;display:flex;align-items:center;gap:28px;padding:0 64px;border-bottom:1px solid var(--line)}
.snav img{height:26px}.snav a{color:var(--dim);font-weight:500}.snav a.on{color:var(--text)}
.price{font-size:44px;font-weight:700;letter-spacing:-1.4px}.price small{font-size:15px;color:var(--dim);font-weight:500;letter-spacing:0}
.ck{display:flex;gap:10px;align-items:flex-start;padding:7px 0;color:var(--text)}.ck svg{color:var(--lime);margin-top:1px}.ck.no{color:var(--faint)}.ck.no svg{color:var(--faint)}
.seg{display:inline-flex;background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:3px}.seg span{padding:7px 14px;border-radius:8px;color:var(--dim);font-weight:500}.seg span.on{background:var(--raise);color:var(--text)}
"""
FONTS = '<link href="https://fonts.googleapis.com/css2?family=Geist:wght@400;500;600;700&family=Geist+Mono:wght@500&display=swap" rel="stylesheet">'
NAV = [("home", "Home", ""), ("live", "Live", ""), ("film", "Videos", '<span class="n">18</span>'), ("grid", "Clips", '<span class="n">67</span>'),
       ("cut", "Studio", PRO), ("folder", "Library", PRO), ("coin", "Paid campaigns", '<span class="dot"></span>')]


def side(on="Home", plan=""):
    nav = "".join(f'<a class="{"on" if l == on else ""}">{ic(i)}{l}{x}</a>' for i, l, x in NAV)
    return f"""<aside class="side"><div class="brand"><img src="{BR}favicon.svg"><b>ClipKontrast</b></div>
<div class="new">{ic("plus",16)}New clips</div><nav class="nav">{nav}</nav><div class="sec">Creators</div>
<div class="cr"><span class="av"><img src="{BR}creator-mizo.jpg"></span>Mizo Plays</div>
<div class="cr" style="color:var(--faint)"><span class="av" style="background:none;border:1px dashed var(--line2)">{ic("plus",12)}</span>Add creator</div>
<div class="grow"></div>{plan}<div class="me" style="margin-top:10px"><span class="av">R</span><div><b>Rahul</b><span>Settings</span></div><span class="ai"><i></i>Gemini</span></div></aside>"""


FREE_CARD = f"""<div class="plan"><div style="display:flex;align-items:center;gap:8px"><span style="color:var(--lime)">{ic("crown",16)}</span><b style="font-weight:600">Free plan</b></div>
<small style="display:block;color:var(--dim);font-size:12px;margin-top:5px;line-height:1.45">Studio, Hype Edit, all styles, live clipping and auto-post with Pro.</small>
<span class="btn sm p" style="width:100%;justify-content:center;margin-top:10px">Get Pro</span></div>"""
TRIAL_CARD = f"""<div class="plan"><div style="display:flex;align-items:center;gap:8px"><span style="color:var(--lime)">{ic("crown",16)}</span><b style="font-weight:600">Pro trial</b><span class="pill l" style="margin-left:auto;height:20px;font-size:11px">2 days left</span></div>
<div class="bar" style="margin-top:10px"><i style="width:33%"></i></div><small style="display:block;color:var(--dim);font-size:12px;margin-top:8px">Keep Studio and every style after it ends.</small>
<span class="btn sm" style="width:100%;justify-content:center;margin-top:10px">Keep Pro</span></div>"""


def app_page(name, body, on="Home", title="Home", plan=FREE_CARD, extra="", right=""):
    html = f"""<!DOCTYPE html><html><head><meta charset="utf-8">{FONTS}<style>{CSS}{EXTRA}</style></head><body><div class="app">{side(on, plan)}
<main class="main">{top(title, right)}<div class="body"><div class="wrap">{body}</div></div></main>{extra}</div></body></html>"""
    (H / f"{name}.html").write_text(html)


def site_page(name, body, on=""):
    links = "".join(f'<a class="{"on" if x == on else ""}">{x}</a>' for x in ("Earn", "Clip maker", "Pro", "Download"))
    html = f"""<!DOCTYPE html><html><head><meta charset="utf-8">{FONTS}<style>{CSS}{EXTRA}</style></head><body><div class="site">
<div class="snav"><span style="display:flex;align-items:center;gap:9px"><img src="{BR}favicon.svg"><b style="font-size:15px;font-weight:600">ClipKontrast</b></span>{links}<span class="grow"></span><span class="btn sm">{ic("user",14)}Rahul</span></div>{body}</div></body></html>"""
    (H / f"{name}.html").write_text(html)


GET_PRO = f'<span class="btn sm" style="border-color:rgba(198,244,50,.4);color:var(--lime)">{ic("crown",14)}Get Pro</span>'

# ------------------------------------------------------------------ p1 Sign in from the app
signin = f"""<div class="scrim"></div><div class="modal" style="left:560px;top:190px;width:520px;padding:30px 30px 26px">
<div style="display:flex;align-items:center;gap:10px"><img src="{BR}favicon.svg" style="width:30px;height:30px"><b style="font-size:17px;font-weight:600">Sign in to ClipKontrast</b><span style="margin-left:auto;color:var(--faint)">{ic("x",18)}</span></div>
<p style="color:var(--dim);margin:12px 0 0;line-height:1.55">Your browser opened <b style="color:var(--text);font-weight:500">clipkontrast.com</b>. Check that it shows this code, then press Approve.</p>
<div style="margin:22px 0 4px;text-align:center;background:var(--bg);border:1px solid var(--line2);border-radius:14px;padding:22px 0">
<div class="mono" style="font-size:40px;letter-spacing:8px;font-weight:500">K7QM-3XRP</div><small style="display:block;color:var(--faint);margin-top:8px">The code works for 10 minutes</small></div>
<div style="display:flex;align-items:center;gap:10px;margin-top:18px;color:var(--dim)"><span style="width:16px;height:16px;border-radius:50%;border:2px solid var(--line2);border-top-color:var(--lime)"></span>Waiting for you to approve…</div>
<div style="display:flex;gap:10px;margin-top:20px"><span class="btn p" style="flex:1;justify-content:center;height:40px">Open clipkontrast.com again{ic("arrow",15)}</span><span class="btn" style="height:40px">Copy link</span></div>
<div style="display:flex;gap:9px;align-items:flex-start;margin-top:18px;padding-top:16px;border-top:1px solid var(--line);color:var(--faint);font-size:12.5px;line-height:1.5">{ic("shield",16)}
<span>You sign in on the website, never in the app, so the app never sees your password. Your account works on up to 3 computers.</span></div></div>"""
home_mini = f"""<h2 class="h1">Good evening, Rahul. <span>What are we clipping?</span></h2>
<div class="card" style="border-radius:16px;padding:8px;margin-top:22px"><div style="display:flex;align-items:center;gap:12px;height:56px;padding:0 10px 0 16px">{ic("link")}<span style="font-size:15px;color:var(--faint);flex:1">Paste a YouTube, Twitch or Kick link</span><span class="btn p" style="height:40px">{ic("spark",16)}Make clips</span></div></div>
<div class="row"><h2>Recent clips</h2><a>All clips</a></div><div class="clips" style="grid-template-columns:repeat(6,1fr)">{"".join(clip(c) for c in CL[:6])}</div>"""
app_page("p1-sign-in", home_mini, extra=signin, right=GET_PRO)

# ------------------------------------------------------------------ p2 Approve on the website
approve = f"""<div style="max-width:520px;margin:110px auto 0"><div class="card" style="padding:34px">
<span style="width:46px;height:46px;border-radius:12px;background:var(--raise);display:grid;place-items:center;color:var(--lime)">{ic("monitor",22)}</span>
<h2 style="font-size:24px;font-weight:600;letter-spacing:-.4px;margin:18px 0 0">Sign in the ClipKontrast app?</h2>
<p style="color:var(--dim);margin:8px 0 0;line-height:1.55">On <b style="color:var(--text);font-weight:500">DESKTOP-RAHUL</b>, as rahul@gmail.com. Only approve if the app on your computer shows this same code.</p>
<div class="mono" style="font-size:34px;letter-spacing:7px;text-align:center;margin:24px 0;padding:18px 0;border:1px solid var(--line2);border-radius:12px;background:var(--bg)">K7QM-3XRP</div>
<div style="display:flex;gap:10px"><span class="btn p" style="flex:1;justify-content:center;height:42px">Approve</span><span class="btn" style="height:42px">That's not me</span></div>
<p style="color:var(--faint);font-size:12.5px;margin:18px 0 0;line-height:1.5">Signed in on 1 of 3 computers. You can sign a computer out anytime from your account.</p></div>
<div class="card" style="padding:16px 18px;margin-top:14px;display:flex;gap:12px;align-items:center"><span style="color:var(--lime)">{ic("gift",20)}</span>
<div><b style="font-weight:600">Thanks for being early</b><small style="display:block;color:var(--dim);font-size:12.5px;margin-top:3px">You used ClipKontrast before Pro, so you get 3 days of Pro free when you approve.</small></div></div></div>"""
site_page("p2-approve", approve)

# ------------------------------------------------------------------ p3 What's locked, in the app
styles = "".join(f'<span class="chip {"on" if n == "Bounce" else "lk" if p else ""}">{n}{PRO if p else ""}</span>' for n, p in
                 [("Bounce", 0), ("Hype", 0), ("Pop", 0), ("Neon", 1), ("Comic", 1), ("Karaoke", 1), ("Box", 1), ("Tall", 1)])
lays = "".join(f'<span class="chip {"on" if n == "Blurred fill" else "lk" if p else ""}">{n}{PRO if p else ""}</span>' for n, p in
               [("Blurred fill", 0), ("Zoomed in", 0), ("Crop", 0), ("Facecam top", 1), ("Split", 1)])
_h = clip(CL[1], hover=True)
_h = _h.replace("grid-template-columns:1fr 1fr", "grid-template-columns:1fr")
_h = _h.replace(f'<span class="btn sm w" style="justify-content:center">{ic("down",14)}Save</span>', f'<span class="btn sm w" style="justify-content:center">{ic("film",14)}Studio<span class="protag" style="background:#1A2100;color:#C6F432">PRO</span></span>')
hovered = _h.replace(f'{ic("cut",14)}Edit</span>', f'{ic("cut",14)}Quick edit</span>')
locks = f"""<h2 class="h1">Good evening, Rahul. <span>What are we clipping?</span></h2>
<div class="card" style="border-radius:16px;padding:8px;margin-top:22px"><div style="display:flex;align-items:center;gap:12px;height:56px;padding:0 10px 0 16px">{ic("link")}<span style="font-size:15px;color:var(--text);flex:1">https://www.twitch.tv/videos/2398811042</span><span class="btn p" style="height:40px">{ic("spark",16)}Make clips</span></div>
<div style="padding:12px 12px 6px;border-top:1px solid var(--line);margin-top:4px"><div style="display:flex;align-items:center;gap:4px;flex-wrap:wrap"><span style="font-size:12px;color:var(--faint);width:70px">Captions</span>{styles}</div>
<div style="display:flex;align-items:center;gap:4px;margin-top:6px;flex-wrap:wrap"><span style="font-size:12px;color:var(--faint);width:70px">Layout</span>{lays}</div>
<div style="display:flex;align-items:center;gap:4px;margin-top:6px"><span style="font-size:12px;color:var(--faint);width:70px">Clips</span><span class="chip on">Up to 5</span><span class="chip lk">As many as the AI finds{PRO}</span></div></div></div>
<div class="row"><h2>Recent clips</h2><span style="display:flex;gap:8px"><span class="btn sm">{ic("zap",14)}Hype Edit{PRO}</span><a>All clips</a></span></div>
<div class="clips" style="grid-template-columns:repeat(6,1fr)">{clip(CL[0])}{hovered}{"".join(clip(c) for c in CL[2:6])}</div>
<p style="color:var(--faint);font-size:12.5px;margin-top:18px">Pro things show a small PRO mark and stay clickable: a click explains what Pro adds, nothing is hidden.</p>"""
app_page("p3-locks", locks, right=GET_PRO)

# ------------------------------------------------------------------ p4 The upgrade card
feats = [("film", "ClipKontrast Studio", "Tracks, keyframes, colour, your own footage"), ("zap", "Hype Edit and effects", "Punch-ins, transitions, sounds, looks in one click"),
         ("type", "All 11 caption styles", "Neon, Comic, Karaoke, Box, Tall and more"), ("monitor", "Facecam layouts", "Streamer camera on top, or split screen"),
         ("live", "Live clipping", "Clips while the stream is still on"), ("send", "Auto-post and schedule", "YouTube, Instagram and TikTok from the app"),
         ("coin", "Pro-only campaigns on Earn", "Higher pay per 1,000 views"), ("folder", "Your library", "Your own fonts, sounds and memes")]
up = f"""<div class="scrim"></div><div class="modal" style="left:430px;top:80px;width:740px;padding:0;overflow:hidden">
<div style="padding:28px 30px 22px;background:linear-gradient(180deg,rgba(198,244,50,.10),transparent)"><span class="pill l">{ic("crown",13)}ClipKontrast Pro</span><span style="float:right;color:var(--faint)">{ic("x",18)}</span>
<h2 style="font-size:26px;font-weight:600;letter-spacing:-.5px;margin:14px 0 0">Neon captions are part of Pro</h2>
<p style="color:var(--dim);margin:6px 0 0">Clip faster, look better, earn more. Everything you have now stays free.</p></div>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:4px 24px;padding:6px 30px 0">{"".join(f'<div style="display:flex;gap:12px;padding:10px 0"><span style="color:var(--lime);margin-top:1px">{ic(i,18)}</span><div><b style="font-weight:600">{t}</b><small style="display:block;color:var(--dim);font-size:12.5px;margin-top:2px">{s}</small></div></div>' for i,t,s in feats)}</div>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;padding:20px 30px 0">
<div class="card" style="padding:16px;border-color:var(--line2)"><small style="color:var(--dim)">Monthly</small><div style="font-size:26px;font-weight:700;margin-top:4px">₹499<span style="font-size:13px;color:var(--dim);font-weight:500"> / month</span></div></div>
<div class="card" style="padding:16px;border-color:var(--lime);position:relative"><span class="pill l" style="position:absolute;right:12px;top:12px;height:20px;font-size:11px">Save 33%</span><small style="color:var(--dim)">Yearly</small><div style="font-size:26px;font-weight:700;margin-top:4px">₹3,999<span style="font-size:13px;color:var(--dim);font-weight:500"> / year</span></div><small style="color:var(--faint)">₹333 a month</small></div></div>
<div style="margin:16px 30px 0;padding:12px 14px;border-radius:10px;background:var(--raise);display:flex;gap:10px;align-items:center;color:var(--dim);font-size:13px">{ic("coin",16)}<span>Pays for itself: about <b style="color:var(--text);font-weight:600">17,000 views</b> on a ₹30-per-1,000 campaign covers a month.</span></div>
<div style="display:flex;gap:10px;align-items:center;padding:20px 30px 26px"><span class="btn p" style="height:44px;flex:1;justify-content:center;font-size:14px">Get Pro on clipkontrast.com{ic("arrow",16)}</span><span class="btn g" style="height:44px">Not now</span></div>
<div style="padding:0 30px 22px;color:var(--faint);font-size:12px">Cancel anytime · Full refund within 7 days of your first payment · Secure checkout by Dodo Payments · Works on up to 3 computers</div></div>"""
app_page("p4-upgrade", locks, extra=up, right=GET_PRO)

# ------------------------------------------------------------------ p5 The pricing page on the website
rows_free = [("Clips from any YouTube, Twitch or Kick link, or a file", 1), ("Unlimited, with your own AI key or free AI on your PC", 1), ("3 caption styles, English and Hinglish", 1),
             ("Quick edit: cut words, trim", 1), ("Up to 5 clips per video", 1), ("Earn: open paid campaigns", 1), ("Studio, Hype Edit, live clipping, auto-post", 0)]
rows_pro = [("Everything in Free", 1), ("ClipKontrast Studio, the full editor", 1), ("Hype Edit, transitions, sounds, looks", 1), ("All 11 caption styles and facecam layouts", 1),
            ("Live clipping while the stream is on", 1), ("Auto-post and schedule to YouTube, Instagram, TikTok", 1), ("As many clips per video as the AI finds", 1), ("Pro-only campaigns on Earn, higher pay", 1)]
col = lambda rows: "".join(f'<div class="ck {"" if ok else "no"}">{ic("check" if ok else "x",16)}<span>{t}</span></div>' for t, ok in rows)
faq = [("Is the free plan really free?", "Yes. Make as many clips as you like with your own AI key or the free AI on your computer. Nothing expires."),
       ("What happens if I cancel?", "Pro stays until the end of what you paid for, then your account moves to Free. Your clips stay."),
       ("How many computers?", "Up to 3 at once. Sign one out from your account to add another."),
       ("Refunds?", "A full refund within 7 days of your first payment, no questions asked.")]
pricing = f"""<div style="max-width:1080px;margin:0 auto;padding:70px 0 40px;text-align:center"><span class="pill l">{ic("crown",13)}ClipKontrast Pro</span>
<h1 style="font-size:52px;font-weight:700;letter-spacing:-2px;margin:18px 0 0">Clip faster. Look better. Earn more.</h1>
<p class="sub" style="font-size:17px;margin-top:12px">Free forever for making clips. Pro for the editor, the styles and the money campaigns.</p>
<div style="display:flex;justify-content:center;gap:12px;margin-top:26px"><span class="seg"><span>Monthly</span><span class="on">Yearly · save 33%</span></span><span class="seg"><span class="on">₹ India</span><span>$ Global</span></span></div>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-top:34px;text-align:left">
<div class="card" style="padding:30px"><b style="font-size:18px;font-weight:600">Free</b><div class="price" style="margin-top:12px">₹0 <small>forever</small></div><p style="color:var(--dim);margin:6px 0 18px">Everything you need to start clipping.</p>{col(rows_free)}<span class="btn" style="width:100%;justify-content:center;height:44px;margin-top:22px">Download free</span></div>
<div class="card" style="padding:30px;border-color:var(--lime);background:linear-gradient(180deg,rgba(198,244,50,.07),var(--panel) 40%)"><div style="display:flex;align-items:center"><b style="font-size:18px;font-weight:600">Pro</b><span class="pill l" style="margin-left:auto">Best value</span></div>
<div class="price" style="margin-top:12px">₹3,999 <small>/ year · ₹333 a month</small></div><p style="color:var(--dim);margin:6px 0 18px">Or ₹499 monthly. Cancel anytime.</p>{col(rows_pro)}<span class="btn p" style="width:100%;justify-content:center;height:44px;margin-top:22px">Get Pro</span></div></div>
<div style="display:flex;justify-content:center;gap:26px;color:var(--faint);font-size:12.5px;margin-top:18px"><span>{ic("shield",14)} Secure checkout by Dodo Payments</span><span>7-day refund</span><span>Cards, UPI and wallets</span><span>Tax included</span></div>
<div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:46px;text-align:left">{"".join(f'<div class="card" style="padding:18px 20px"><b style="font-weight:600">{q}</b><small style="display:block;color:var(--dim);font-size:13px;margin-top:6px;line-height:1.5">{a}</small></div>' for q,a in faq)}</div></div>"""
site_page("p5-pricing", pricing, on="Pro")

# ------------------------------------------------------------------ p6 Existing users: 3 days of Pro
trial = f"""<div class="card" style="display:flex;align-items:center;gap:16px;padding:16px 18px;border-color:rgba(198,244,50,.35);background:linear-gradient(90deg,rgba(198,244,50,.09),var(--panel))">
<span style="width:42px;height:42px;border-radius:11px;background:rgba(198,244,50,.14);display:grid;place-items:center;color:var(--lime)">{ic("gift",21)}</span>
<div><b style="font-size:14px;font-weight:600">Thanks for being early, Rahul. Pro is yours free for 3 days.</b><small style="display:block;color:var(--dim);font-size:12.5px;margin-top:3px">Studio, Hype Edit, every caption style, live clipping and auto-post are on. 2 days 23 hours left.</small></div>
<span class="btn sm" style="margin-left:auto">See what's in Pro</span><span style="color:var(--faint)">{ic("x",16)}</span></div>
<h2 class="h1" style="margin-top:30px">What are we clipping today?</h2>
<div class="card" style="border-radius:16px;padding:8px;margin-top:18px"><div style="display:flex;align-items:center;gap:12px;height:56px;padding:0 10px 0 16px">{ic("link")}<span style="font-size:15px;color:var(--faint);flex:1">Paste a YouTube, Twitch or Kick link</span><span class="btn p" style="height:40px">{ic("spark",16)}Make clips</span></div></div>
<div class="row"><h2>Recent clips</h2><span style="display:flex;gap:8px"><span class="btn sm">{ic("zap",14)}Hype Edit</span><a>All clips</a></span></div><div class="clips" style="grid-template-columns:repeat(6,1fr)">{"".join(clip(c) for c in CL[:6])}</div>
<div class="card" style="margin-top:26px;padding:14px 16px;display:flex;gap:12px;align-items:center;opacity:.92"><span style="color:var(--faint)">{ic("clock",18)}</span><div><b style="font-weight:500">When the 3 days end</b><small style="display:block;color:var(--faint);font-size:12.5px;margin-top:2px">(shown then, once) "Your Pro trial ended. Your clips stay. Keep Studio and every style for ₹333 a month." · Keep Pro · Maybe later</small></div></div>"""
app_page("p6-trial", trial, plan=TRIAL_CARD)

# ------------------------------------------------------------------ p7 Earn: Pro-only campaigns
def camp(img, title, who, rate, extra, pro=False, member=False):
    badge = f'<span class="pill l" style="position:absolute;left:12px;top:12px;background:#C6F432;color:#1A2100;font-weight:700">{ic("crown",12)}PRO ONLY</span>' if pro else '<span class="pill gr" style="position:absolute;left:12px;top:12px">Open to all</span>'
    cta = (f'<span class="btn p" style="width:100%;justify-content:center">{ic("crown",15)}Get Pro to join</span><small style="display:block;text-align:center;color:var(--faint);font-size:12px;margin-top:8px">Pays 2× the open campaigns</small>' if pro and not member
           else f'<span class="btn {"p" if not pro else "w"}" style="width:100%;justify-content:center">Join and send clips{ic("arrow",15)}</span>')
    return f"""<div class="card" style="overflow:hidden;{'border-color:rgba(198,244,50,.45)' if pro else ''}"><div style="position:relative;height:170px"><img src="{BR}{img}" style="width:100%;height:100%;object-fit:cover;object-position:center 30%">{badge}</div>
<div style="padding:18px"><b style="font-size:16px;font-weight:600">{title}</b><small style="display:block;color:var(--dim);margin-top:4px">{who}</small>
<div style="display:flex;align-items:baseline;gap:8px;margin-top:14px"><span style="font-size:28px;font-weight:700;color:{'var(--lime)' if pro else 'var(--text)'}">{rate}</span><span style="color:var(--dim)">per 1,000 views</span></div>
<small style="display:block;color:var(--faint);margin:6px 0 16px">{extra}</small>{cta}</div></div>"""
earn = f"""<div style="display:flex;align-items:flex-end;justify-content:space-between"><div><h2 class="h1">Paid campaigns</h2><p class="sub">Post clips and get paid for every 1,000 views, straight to UPI.</p></div><span class="tabs"><span class="on">All</span><span>Pro only</span><span>Open</span></span></div>
<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin-top:26px">
{camp("demo-hype.jpg", "Valorant Masters × Snax", "Snax Gaming · Shorts, Reels", "₹60", "₹3,00,000 pool · 9 days left · max ₹6,000 per clip", pro=True)}
{camp("demo-jonathan.jpg", "GTA 6 Launch × Mizo Plays", "Mizo Plays · Shorts, Reels, X", "₹30", "₹1,09,940 left · 4 days left · max ₹2,000 per clip")}
{camp("demo-jonathan.jpg", "Football Cup Finals", "Jonathan Gaming · Shorts", "₹25", "₹75,000 pool · starts in 2 days")}</div>
<p style="color:var(--faint);font-size:12.5px;margin-top:18px">Pro-only campaigns are checked on clipkontrast.com when someone joins or sends a clip, so they can't be opened from a changed app.</p>"""
app_page("p7-earn-pro", earn, on="Paid campaigns", title="Paid campaigns")

# ------------------------------------------------------------------ p8 The account: plan and computers
acct = f"""<div style="max-width:880px;margin:0 auto;padding:56px 0"><h1 style="font-size:32px;font-weight:700;letter-spacing:-.8px;margin:0">Your account</h1>
<div class="card" style="padding:24px;margin-top:24px;display:flex;align-items:center;gap:18px;border-color:rgba(198,244,50,.35)"><span style="width:48px;height:48px;border-radius:12px;background:rgba(198,244,50,.14);display:grid;place-items:center;color:var(--lime)">{ic("crown",22)}</span>
<div><b style="font-size:17px;font-weight:600">ClipKontrast Pro · Yearly</b><small style="display:block;color:var(--dim);margin-top:4px">Renews on 1 Dec 2027 for ₹3,999 · Paid with UPI</small></div><span class="btn" style="margin-left:auto">Invoices</span><span class="btn g">Cancel plan</span></div>
<div class="row" style="margin-top:34px"><h2>Your computers <span style="color:var(--faint);font-weight:500">· 2 of 3</span></h2></div>
<div class="card list">{"".join(f'<div class="it"><span style="width:36px;height:36px;border-radius:9px;background:var(--raise);display:grid;place-items:center;color:var(--dim)">{ic("monitor",18)}</span><div style="flex:1"><b>{n}</b><small>{s}</small></div>{x}</div>' for n,s,x in [("DESKTOP-RAHUL","This computer · signed in 12 Nov · used today",'<span class="pill gr">Active</span>'),("LAPTOP-HP-15","Signed in 28 Nov · used 2 days ago",'<span class="btn sm">Sign out</span>')])}</div>
<p style="color:var(--faint);font-size:12.5px;margin-top:12px;line-height:1.5">Pro works on up to 3 computers. A computer you sign out stops being Pro within a few hours, even if it's offline only a little longer.</p></div>"""
site_page("p8-account", acct)
print("written", len(list(H.glob("p[0-9]-*.html"))))
