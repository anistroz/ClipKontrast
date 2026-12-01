# ClipKontrast Pro (mockups, for approval)

Free stays a real tool: clips from any link, unlimited with your own AI key or the free AI on your PC, 3 caption
styles, English and Hinglish, Quick edit, up to 5 clips a video, and Earn's open campaigns. Pro adds Studio, Hype
Edit and effects, every caption style and the facecam layouts, live clipping, auto-post, the library, unlimited clips
per video, and Pro-only campaigns on Earn that pay more per view.

| Screen | What it shows |
|---|---|
| `01-sign-in.jpg` | Signing in from the app: the browser opens clipkontrast.com and the app shows a code to check |
| `02-approve.jpg` | The website: approve the app's code (and the 3-day thank-you for people who used the app before Pro) |
| `03-locks.jpg` | What's Pro in the app: a small PRO mark on styles, layouts, Studio, Hype Edit; nothing hidden |
| `04-upgrade.jpg` | The card a click on anything Pro opens: what Pro adds, ₹499 a month or ₹3,999 a year, "pays for itself" |
| `05-pricing.jpg` | The pricing page: Free vs Pro, India and global prices, Dodo checkout, FAQ |
| `06-trial.jpg` | People who used the app before Pro: 3 days of Pro, a countdown, and the one message when it ends |
| `07-earn-pro.jpg` | Earn: a Pro-only campaign at a higher rate next to the open ones |
| `08-account.jpg` | The account page: the plan and the computers signed in (up to 3) |

Campaigns, names and numbers in these pictures are examples.

## How Pro is kept safe

- **The website decides.** Signing in happens on clipkontrast.com (the app never sees the password). The app gets its
  own sign-in token, of which the website keeps only a hash.
- **A signed licence, per computer.** The website signs each licence (Ed25519) with a private key only it has. The
  app checks the signature with the public key built into it, and that the licence is for this computer. A licence
  changed by hand, copied to another computer, past its date, or used with the clock turned back counts as Free.
- **Short-lived.** A licence lasts 3 days and is renewed every few hours while online, so a cancelled plan or a
  computer signed out stops being Pro quickly; offline use keeps working for a few days.
- **Locks where the work is done.** Styles, layouts, effects, clip counts, Studio, live and posting are checked in
  the app's engine (the render, the job, the routes), not only in the page.
- **Earn's Pro-only campaigns are checked on the website**, when someone joins or sends a clip: nothing an app does
  can open them.
- **At most 3 computers per account**, the 3-day trial once per account and once per computer.
- Before launch: make the GitHub repository private, so the code that checks Pro isn't public.

`screens.py` writes these mockups as HTML (it uses the redesign's design system and brand files).
