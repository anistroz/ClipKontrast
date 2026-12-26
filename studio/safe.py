"""Small helpers for what is safe to show a user."""
import re

_PATH = re.compile(r"(?:[A-Za-z]:)?[\\/][^\s'\"]*[\\/][^\s'\"]+")


class Expected(RuntimeError):
    """Something the person can act on and nothing is broken (a channel link where a video's was needed, a stream that is
    still live): said as it is, and never sent by itself as a problem report."""


def friendly(e, limit=600) -> str:
    """An error message for the user: trimmed, with any server file paths removed. A missing ffmpeg, which Windows
    reports only as "the system cannot find the file specified", is said in plain words with what to do."""
    from . import tools
    text = str(e)
    if isinstance(e, MemoryError) or re.search(r"allocate memory|bad.?alloc|out of memory|MemoryError|Unable to allocate", text, re.I):
        return ("Your computer ran out of memory while working on this video. Close other programs (browser tabs, "
                "games), then try again. ClipKontrast needs about 4 GB of free memory; a long stream needs more.")
    if re.search(r"No space left on device|Errno 28|WinError 112|There is not enough space on the disk", text, re.I):
        return ("Your computer's drive is full, so the video couldn't be saved. Free some space (delete old videos in "
                "All videos, empty the Recycle Bin), or move ClipKontrast's storage to a bigger drive in Settings, Storage.")
    if re.search(r"WinError 4551|Application Control policy", text, re.I):
        return ("Windows blocked one of ClipKontrast's files (Smart App Control, which stops apps that aren't signed "
                "yet). Open Windows Security, App & browser control, Smart App Control settings, and turn it off; or add "
                "ClipKontrast's folder to the exclusions of your antivirus. Then restart ClipKontrast and try again.")
    if re.search(r"WinError (5|32)\b|Errno 13\b|Access is denied|Permission denied|being used by another process", text, re.I):
        return ("Another program was holding one of ClipKontrast's files (usually an antivirus scanning it). Try again; "
                "if it keeps happening, add ClipKontrast's folders to your antivirus's exclusions: the app's own "
                "folder and the folder your videos and clips are kept in (Settings, Storage).")
    # Only YouTube's own answer counts, not a note one of the other ways of asking left behind it ("(tried 5 ways) (...)").
    main = text.split(" (tried ", 1)[0]
    if re.search(r"This live event will begin|Premieres in|is_upcoming", main, re.I):
        return "This stream or premiere hasn't started yet. Clip it once it's live (Clip a live stream), or after it's over."
    if re.search(r"live event has ended|live stream recording is not available|post.live", main, re.I):
        return POST_LIVE
    why = download_reason(main)
    if why:                     # a refused download, said in plain words instead of "ffmpeg exited with code 3436169992"
        return why
    if re.search(r"timed out|Remote end closed connection|Connection reset|forcibly closed|IncompleteRead|"
                 r"Connection aborted|Connection broken|getaddrinfo failed|Temporary failure in name resolution", main, re.I):
        # the site's own words kept after it, short, so a bug report still says what really happened
        said = _PATH.sub("[file]", re.sub(r"\x1b\[[0-9;]*m", "", main)).strip().splitlines()
        said = re.sub(r"^(ERROR:\s*)?(\[download\]\s*)?(Got error:\s*)?", "", said[-1] if said else "")[:140]
        return NET_DROP + (f" (Details: {said})" if said else "")
    return tools.explain(e) or _PATH.sub("[file]", text[-limit:])


_UPLOAD = " If it keeps happening, download the video yourself and upload the file here."
# What a failed download really means, said so that anyone understands it. The number stays in, for bug reports.
# (From PeakCut upstream, MIT.)
DOWNLOAD = {
    "401": "The website wants you to be signed in to watch this video, so it wouldn't let ClipKontrast download it (error 401). Download the video yourself and upload the file here.",
    "403": "The website (like YouTube) blocked the download for now (error 403: access denied). Your video and your setup are fine. Wait a few minutes and press Try again." + _UPLOAD,
    "404": "The website says this video isn't there (error 404: not found). It may have been deleted or made private. Open the link in your browser to check.",
    "429": "The website says there have been too many downloads from your internet connection (error 429). Wait 15 to 30 minutes, then press Try again." + _UPLOAD,
    "4XX": "The website refused to send this video (error 4xx). Wait a few minutes and press Try again." + _UPLOAD,
    "5XX": "The website is having problems of its own right now (error 5xx: server error). Nothing is wrong on your side. Wait a few minutes and press Try again.",
}
_FF_EXIT = re.compile(r"ffmpeg exited with code (-?\d+)", re.I)
_HTTP = re.compile(r"HTTP Error (401|403|404|429|5\d\d)|Server returned (401|403|404|429|4XX|5XX|5\d\d)", re.I)


def download_reason(s: str):
    """The plain-words reason a download failed, or None when this isn't one we know."""
    s = re.sub(r"\x1b\[[0-9;]*m", "", str(s or ""))
    code = None
    m = _HTTP.search(s)
    if m:
        code = (m.group(1) or m.group(2)).upper()
    else:
        m = _FF_EXIT.search(s)
        if m:           # ffmpeg exits with minus a four-byte tag: 0xF8 and then the HTTP status, as letters
            tag = ((-int(m.group(1))) & 0xFFFFFFFF).to_bytes(4, "little")
            if tag[:1] == b"\xf8":
                code = tag[1:].decode("ascii", "replace")
    if code and code.startswith("5"):
        code = "5XX"
    return DOWNLOAD.get(code)


POST_LIVE = ("YouTube hasn't made this stream's replay available yet, so it can't be downloaded. After a long stream YouTube "
             "can take many hours to finish the replay, and for a stream of 12 hours or more it may keep only part of it, "
             "or none. What works now: upload the video file instead (the raw stream or clips from Drive), or clip it "
             "live next time with Clip a live stream.")

NET_DROP = ("The connection kept dropping while this video was downloading, even after many tries. Check your internet "
            "(a VPN or a busy Wi-Fi often causes it), then try again. For a very long stream, use Exact moment so only "
            "the part you want is downloaded, or upload the video file instead.")


_LINK_WHY = (
    (r"private video|video is private", "This video is private, so it can't be opened. Ask for a public link."),
    (r"members.only|join this channel|available to this channel's members", "This video is for the channel's members only, so it can't be downloaded."),
    (r"confirm your age|age.restricted|inappropriate for some users", "YouTube only shows this video to signed-in adults, so it can't be downloaded."),
    (r"not (made this video )?available in your country|geo.?restrict|blocked it in your country", "This video isn't available in your country."),
    (r"live event will begin|premieres in|is_upcoming|this live event", "This stream or premiere hasn't started yet. Clip it once it's live, or after."),
    (r"has been removed|account .*terminated|no longer available|video unavailable|this video is unavailable", "YouTube says this video is unavailable: it was removed, made private, or blocked."),
    (r"http error 429|too many requests", "YouTube asked ClipKontrast to slow down. Wait a few minutes, then try again."),
    (r"unsupported url|is not a valid url|no video formats found", "That isn't a link to a single video. Open the video itself and copy its link."),
    (r"requested format is not available|only images are available", "YouTube didn't offer this video's picture and sound right now. Try again in a few minutes."),
    (r"timed out|connection reset|remote end closed|getaddrinfo failed|name resolution|network is unreachable", "The internet connection dropped while opening the link. Check your internet, then try again."),
)


def link_reason(e) -> str:
    """Why a video link couldn't be opened, in plain words (the video site's own reason, not a guess)."""
    text = re.sub(r"\x1b\[[0-9;]*m", "", str(e))
    for pat, why in _LINK_WHY:
        if re.search(pat, text, re.I):
            return why
    short = _PATH.sub("[file]", re.sub(r"^(ERROR:\s*)?(\[[^\]]+\]\s*[\w-]*:\s*)?", "", text.strip().splitlines()[-1] if text.strip() else ""))[:180]
    return "Couldn't open that video" + (f": {short}" if short else ". Check the link is public and complete.")
