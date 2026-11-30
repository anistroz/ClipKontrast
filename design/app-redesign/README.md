# ClipKontrast app redesign (mockups, for approval)

A calmer app: one screen, one job. Paste a link, get clips. Everything else stays quiet until it's needed.

| Screen | What it shows |
|---|---|
| `01-home.jpg` | Home: the one input, what's being made now, recent clips (Edit / Save on hover), one Earn line |
| `02-home-options.jpg` | The caption, layout and clip options, folded into one line until opened |
| `03-clips.jpg` | All clips: filters (All, Not posted, Posted, In a campaign), sort, select several to download, post, delete or Hype Edit |
| `04-clip-details.jpg` | One clip: player, why the AI picked it, Edit / Open in Studio / Download / Send to campaign, title, hashtags, post to each platform |
| `05-video.jpg` | One video: its progress step by step, and its clips as they're made |
| `06-live.jpg` | Live: the stream recording, clip the last 30 s / 60 s / 2 min, auto-clips, channels watched |
| `07-creator.jpg` | A creator: their numbers, and their clips, videos and activity |
| `08-earn.jpg` | Earn: money on its way, views, level, and the live campaign with its update |
| `09-library.jpg` | Library: fonts, sounds, memes and videos for the editor and Studio |
| `10-settings.jpg` | Settings, grouped: AI, profile, connected accounts, storage, notifications, help and updates |
| `11-search.jpg` | Search and commands (Ctrl K): clips, creators, videos and actions in one place |
| `12-notifications.jpg` | Notifications and What's new behind the bell (no more ticker across the top) |
| `13-first-run.jpg` | The first time: one input and three steps (AI, accounts, Earn) |

## The design system

- One typeface (Geist), three text sizes (28 / 15 / 13.5), one spacing scale.
- Warm near-black surfaces: `#0E0D0C` background, `#141312` panels, `#242120` lines; text `#EDE9E5`, secondary `#9A928B`.
- Lime `#C6F432` only for the main action on a screen and for small status marks. Red only for Live.
- Six places in the sidebar: Home, Clips, Studio, Live, Earn, Library. Creators below. Settings, Report a problem and Check for updates live in the profile menu.
- Actions show on hover; lists filter with tabs; anything optional folds into one line.

`screens.py` writes these mockups as HTML (it reads the brand files and sample clips from the working copy it was made in).
