"""Run the test suite against a throwaway copy of the app.

    python tests/run.py

Starts ClipKontrast on a spare port with an empty, temporary data folder, runs the tests against it, then stops it and
deletes the folder. Your real data and your running server are never touched. No AI key is needed: the tests cover accounts, permissions, limits and the queue, not clip quality."""
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PORT = int(os.environ.get("CLIPKONTRAST_TEST_PORT", "8799"))
BASE = f"http://127.0.0.1:{PORT}"


def main() -> int:
    data = Path(tempfile.mkdtemp(prefix="clipkontrast-test-"))
    env = {**os.environ, "CLIPKONTRAST_DATA": str(data), "CLIPKONTRAST_PORT": str(PORT), "CLIPKONTRAST_PUBLIC_URL": BASE,
           "CLIPKONTRAST_HOST": "127.0.0.1", "CLIPKONTRAST_AUTO_RELOAD": "0", "DATABASE_URL": "",
           "CLIPKONTRAST_ACCOUNTS": "1", "CLIPKONTRAST_FETCH_MODEL": "0", "CLIPKONTRAST_UPDATE_CHECK": "0",                   # these tests are about people signing in; tests/test_local.py covers the default
           # nothing outside this machine is contacted: no AI, no email, no Google sign-in
           "CLIPKONTRAST_SMTP_HOST": "", "CLIPKONTRAST_VERIFY_EMAIL": "1",   # the tests cover the confirm-your-email rule
           "GOOGLE_CLIENT_ID": "", "GOOGLE_CLIENT_SECRET": "", "GOOGLE_CLIENT_FILE": "", "PYTHONUNBUFFERED": "1",
           "CLIPKONTRAST_AI_KEY": "", "CLIPKONTRAST_AI_KEY_FILE": "", "CLIPKONTRAST_AI_MODELS": "",
           "CLIPKONTRAST_WHISPER": "0",                                      # Whisper is never installed from the internet here
           "CLIPKONTRAST_UPLOAD_PART_MB": "5", "CLIPKONTRAST_MAX_UPLOAD_MB": "64"}
    log = data / "server.log"
    failed = []
    with log.open("w", encoding="utf-8") as out:
        server = subprocess.Popen([sys.executable, "-m", "studio.server"], cwd=ROOT, env=env, stdout=out, stderr=subprocess.STDOUT)
    try:
        for _ in range(90):
            try:
                urllib.request.urlopen(BASE + "/healthz", timeout=2)
                break
            except Exception:  # noqa: BLE001
                if server.poll() is not None:
                    print(log.read_text(encoding="utf-8", errors="replace")[-2000:])
                    return 1
                time.sleep(1)
        else:
            print("The test server did not start.")
            return 1
        only = os.environ.get("CLIPKONTRAST_TEST_ONLY", "")
        runs = [("permissions", ["tests/test_permissions.py", BASE, str(ROOT), sys.executable]),
                ("Earn: campaigns, links, cross-checks, budget and payouts", ["tests/test_earn.py", BASE, str(ROOT), sys.executable]),
                ("Earn: a clipper's own handles on every platform count as theirs", ["tests/test_earn_handles.py"]),
                ("ClipKontrast Pro through Dodo Payments: checkout, return check, signed webhooks, cancel, grants", ["tests/test_billing.py"]),
                ("ClipKontrast Pro licences: app sign-in, signed licences, devices, trial, every lock, Pro-only campaigns", ["tests/test_pro.py"]),
                ("ClipKontrast Pro in a browser: the Pro page, signing the app in on the website, PRO marks, the upgrade card", ["tests/test_pro_ui.py", str(ROOT)]),
                ("Pro's price by where the visitor is: India's address ranges, rupees or dollars decided by the website", ["tests/test_geo.py"]),
                ("the app's window opens the app after starts and updates, never stuck on the loading screen", ["tests/test_desktop_window.py"]),
                ("Earn-only website: clip-making off, Earn on", ["tests/test_earn_only.py", str(ROOT)]),
                ("confirming the email with a six-digit code", ["tests/test_otp.py", str(ROOT)]),
                ("mail through Brevo's web API", ["tests/test_mail_api.py"]),
                ("Earn: handles with dots, and campaign states", ["tests/test_earn_states.py"]),
                ("Earn: public view numbers count only clips that can be trusted", ["tests/test_public_views.py"]),
                ("Earn: levels, premium campaigns, badges and the weekly leaderboard", ["tests/test_levels.py"]),
                ("Earn: applying, approval and levels in a browser", ["tests/test_levels_ui.py", str(ROOT)]),
                ("Earn: applying to a premium campaign before it opens", ["tests/test_soon_apply_ui.py", str(ROOT)]),
                ("the website's top bar fits every screen, the same on every page, with a phone menu", ["tests/test_site_nav.py", str(ROOT)]),
                ("after a payout: the card to share in three looks, and clippers' stories in a browser", ["tests/test_stories_ui.py", str(ROOT)]),
                ("Hearing laughs, cheers and music; headings platforms hold back", ["tests/test_sounds.py"]),
                ("Pieces of long streams: broken sound swapped for the video's own", ["tests/test_piece_sound.py"]),
                ("Editor cuts on a long stream's clips land where they were made", ["tests/test_piece_edit.py"]),
                ("Following the face in clips filled to the screen", ["tests/test_faces.py"]),
                ("Problems reporting themselves, when turned on", ["tests/test_autoreport.py"]),
                ("The clip editor: edits, transitions, sounds, looks, text effects, preview", ["tests/test_editor.py"]),
                ("The clip editor in a browser: edit every way, export", ["tests/test_editor_ui.py", str(ROOT)]),
                ("Add your take: someone's own recording on a clip, every way, remade, taken off", ["tests/test_take.py"]),
                ("Add your take in a browser with a pretend camera: record, change, a phone video, a blocked camera", ["tests/test_take_ui.py", str(ROOT)]),
                ("Reels: the words on screen, edits, exact times, copied looks, and whose reels they are", ["tests/test_reels.py"]),
                ("Reels: the engine draws every style, a shot and the sound", ["tests/test_reel_engine.py"]),
                ("Reels in a browser: Create, the swipe, the editor, My reels, Styles", ["tests/test_reels_ui.py", str(ROOT)]),
                ("The app in a browser: Home, the Editor page, the Library, Hype Edit all", ["tests/test_app_ui.py", str(ROOT)]),
                ("abuse and limits", ["tests/test_abuse.py", BASE, str(ROOT)]),
                ("queue under load", ["tests/test_load_queue.py", str(ROOT)]),
                ("deleting and bulk actions", ["tests/test_delete.py"]),
                ("big uploads in pieces", ["tests/test_upload_parts.py", BASE]),
                ("AI services", ["tests/test_ai.py"]),
                ("no sign-in, and the AI key from the dashboard", ["tests/test_local.py"]),
                ("Hindi and Urdu captions in Roman letters", ["tests/test_roman.py"]),
                ("turning captions off and back on", ["tests/test_captions.py"]),
                ("connecting YouTube, Instagram and TikTok", ["tests/test_connect.py"]),
                ("the new-version notice", ["tests/test_updates.py"]),
                ("Check for updates, and the What's new line", ["tests/test_update_check.py"]),
                ("no limits by default", ["tests/test_limits.py"]),
                ("captions never overlap, stuck clips, sentence endings", ["tests/test_stuck.py"]),
                ("ad breaks and frozen screens", ["tests/test_static.py"]),
                ("answers that are not quite right", ["tests/test_answer.py"]),
                ("knowing which game a stream is", ["tests/test_games.py"]),
                ("finding the facecam in a gaming stream", ["tests/test_facecam.py"]),
                ("a small facecam in a busy game, wherever it is", ["tests/test_facecam_positions.py"]),
                ("a clip starts with its own first moment, not a frozen picture", ["tests/test_first_frame.py"]),
                ("long Twitch/Kick videos fetched piece by piece; an empty Gemini answer said plainly", ["tests/test_hls_and_empty_ai.py"]),
                ("Rising now: your streamers' fastest-growing new videos; pictures reach every AI", ["tests/test_rising.py"]),
                ("Careful mode: live batches judged with pictures, two approvals for a clip", ["tests/test_live_review.py"]),
                ("Rising now and Careful mode in a browser", ["tests/test_rising_careful_ui.py", str(ROOT)]),
                ("Pro from your payout: nothing to pay today, the price comes out of the payout", ["tests/test_pro_from_payout.py"]),
                ("decision import: reopen a wrong rejection, only clips sent in by a date", ["tests/test_import_reopen.py"]),
                ("launch offer in a browser: prices on the home page, the real spots left, the popup once", ["tests/test_launch_ui.py", str(ROOT)]),
                ("Pro from your payout in a browser: the offer, the sum, Pro on; the admin's payout", ["tests/test_pro_payout_ui.py", str(ROOT)]),
                ("Pro switched off: every feature free in the app and on Earn, no prices, nothing taken from payouts", ["tests/test_pro_off.py", str(ROOT)]),
                ("the facecam where most clips found it, remembered per streamer", ["tests/test_facecam_memory.py"]),
                ("cut silences and filler words; the AI checks each facecam", ["tests/test_tighten.py"]),
                ("facecam set by hand, free local AI, moments without AI", ["tests/test_neon_ideas.py"]),
                ("Hinglish captions model; webcam and game set before clipping", ["tests/test_hinglish_frame.py"]),
                ("the creator tag: the streamer's channel on the clip", ["tests/test_creator_tag.py"]),
                ("a clip's sound at one steady loudness from its first second (no glitch at the start)", ["tests/test_audio_level.py"]),
                ("from PeakCut: thinking models, a free Ollama slot for live, clip times in order, huge settings", ["tests/test_upstream_dec.py"]),
                ("Find Moments: clips of exactly what was asked for", ["tests/test_find_moments.py"]),
                ("clippers' stories: optional, never tied to money, shown only when agreed and featured", ["tests/test_stories.py"]),
                ("Find Moments in a browser: the ask box, the moments to pick, making them into clips", ["tests/test_find_ui.py", str(ROOT)]),
                ("viral moments: chat replay, final pick; telling people their AI stopped", ["tests/test_viral.py"]),
                ("captions in the right language: English stays English, each clip checked", ["tests/test_caption_language.py"]),
                ("clip an exact moment: start and end chosen, one clip of exactly that", ["tests/test_exact_moment.py"]),
                ("recording only when asked: Stop sticks, closing the app stops, auto-record by hand", ["tests/test_recording_control.py"]),
                ("a creator's last stream, ready to clip when they aren't live", ["tests/test_last_stream.py"]),
                ("fixes for what clippers reported: chat, held files, bot checks, Gemini, tags, zip updates", ["tests/test_field_reports.py"]),
                ("admin overview: numbers counted over every account, not the newest 2,000", ["tests/test_admin_totals.py"]),
                ("bug reports of 22-25 November: YouTube reload error, busy Gemini, stuck clips, speech model, Mac captions", ["tests/test_reports_nov25.py"]),
                ("bug reports of 8-26 December: little memory, files Windows locked, a clip that hangs, deleted stays deleted, connecting YouTube", ["tests/test_reports_dec26.py", str(ROOT)]),
                ("two copies started at once: one launcher, job files that never trip each other", ["tests/test_two_copies.py"]),
                ("from PeakCut upstream: live buffer times, a clip never cut into a stub", ["tests/test_live_times.py"]),
                ("from PeakCut upstream: live stop during the lookup, a hung ffmpeg killed", ["tests/test_live_stop.py"]),
                ("from PeakCut upstream: a waiting live clip keeps its footage", ["tests/test_live_buffer.py"]),
                ("from PeakCut upstream: AI rate limits waited out, a daily limit goes to the next model", ["tests/test_retry_upstream.py"]),
                ("from PeakCut upstream: visitor address, clip download names, uploads left behind, caption track", ["tests/test_upstream_phase1.py"]),
                ("from PeakCut upstream: the AI listens to a clip (Gemini) for the cut, heading and English captions", ["tests/test_listen.py"]),
                ("from PeakCut upstream: your own big text and description on every clip, hashtags", ["tests/test_own_text.py"]),
                ("Launch a campaign: requests from creators and brands, pricing, admin list", ["tests/test_launch.py"]),
                ("paid campaigns in the app: the website feed, pictures, Home and Paid campaigns, the admin editor", ["tests/test_campaigns_app.py", str(ROOT)]),
                ("facecam-on-top layout and caption styles, rendered", ["tests/test_layouts_styles.py"]),
                ("new caption styles, Hindi script, your @handle, auto zoom", ["tests/test_looks.py"]),
                ("never 'nothing found': the liveliest parts are clipped; Hindi listens to less", ["tests/test_safety_net.py"]),
                ("live clipping in one step from the home screen", ["tests/test_live_quick.py"]),
                ("faster: several clips at once, the quick model for Hindi, step times", ["tests/test_speed.py"]),
                ("campaign resource library: raw clips, best moments, Clip in app", ["tests/test_resources.py"]),
                ("Hindi and other languages: Whisper, detection, captions", ["tests/test_languages.py"]),
                ("fetching a stretch of a long YouTube video", ["tests/test_downloads.py"]),
                ("the Windows app updating itself", ["tests/test_selfupdate.py"]),
                ("download page, its links, a campaign note, new columns on an older database", ["tests/test_download_page.py"]),
                ("website basics: the 404 page, titles, descriptions, phone menus, footers, the copyright year", ["tests/test_site_basics.py", str(ROOT)]),
                ("ended campaigns as a showcase, and the campaign order", ["tests/test_showcase.py"]),
                ("bug reports from the app on someone's computer", ["tests/test_bug_reports.py", "local"]),
                ("bug reports on the website: limits, screenshots, who reads them", ["tests/test_bug_reports.py", "website"]),
                ("fresh installs: ffmpeg, the speech model, AI errors", ["tests/test_tools.py"]),
                ("the storage folder: full drive, open, move", ["tests/test_storage.py"]),
                ("security: visitor address, email addresses, Google sign-in, prompts", ["tests/test_hardening.py"]),
                ("from PeakCut upstream: full videos deleted after a set time, each clip keeps its part", ["tests/test_keep_videos.py"]),
                ("from PeakCut upstream: Pause AI on a live recording, the recording goes on", ["tests/test_pause_ai.py"]),
                ("from PeakCut upstream: pictures from along the video in Clip an exact moment", ["tests/test_moment_strip.py"]),
                ("from PeakCut upstream: podcast split screen, two people stacked, one full, switching with the camera", ["tests/test_split.py"]),
                ("from PeakCut upstream: a failed download said in plain words, a clip's part tried three times", ["tests/test_download_reasons.py"]),
                ("security audit: stronger password hashing with upgrade at sign-in, no server name, escaped text", ["tests/test_security_audit.py"]),
                ("long logs, the machine monitor, failed recordings, admin day totals", ["tests/test_robustness.py"])]
        for name, args in runs:
            if only and only.lower() not in name.lower():
                continue
            print(f"\n=== {name} ===", flush=True)
            r = subprocess.run([sys.executable, *args], cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
            lines = (r.stdout + r.stderr).splitlines()
            passed = sum(1 for x in lines if x.startswith("PASS"))
            for x in lines:
                if not x.startswith("PASS") and x.strip():
                    print("  " + x)
            print(f"  {passed} checks passed")
            if r.returncode != 0 or any(x.startswith("FAIL") for x in lines):
                failed.append(name)
    finally:
        server.terminate()
        try:
            server.wait(timeout=15)
        except subprocess.TimeoutExpired:
            server.kill()
        shutil.rmtree(data, ignore_errors=True)
    print("\nFAILED: " + ", ".join(failed) if failed else "\nAll tests passed.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
