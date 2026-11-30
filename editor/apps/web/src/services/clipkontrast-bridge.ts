/**
 * ClipKontrast: a clip made in the ClipKontrast app, opened as a Studio project.
 *
 * The app opens /studio/#/new?dimensions=1080x1920&fps=30&ck=<video id>/<clip id>. Once that empty project exists, this
 * asks the app for the clip (GET /api/jobs/<video>/clips/<clip>/studio): its picture laid out as the clip has it (9:16,
 * no captions or big text burned in), its words, its big text and its loudest moments, all in the clip's own seconds.
 * The picture goes on the main video track, the words become captions (word by word, on the Captions track), the big
 * text a text layer where the clip had it, and the loud moments markers named "Hype". Everything is an ordinary layer
 * afterwards: change it, move it, delete it.
 */
import { useProjectStore } from "../stores/project-store";
import { insertTimelineOverlay } from "../stores/project/insert-timeline-overlay";
import { toast } from "../stores/notification-store";

export interface CkWord { s: number; e: number; w: string }
export interface CkBundle {
  title: string; video: string; duration: number; width: number; height: number; fps: number;
  hook: string; hook_y: number; cap_y: number; style: string; words: CkWord[]; markers: { t: number; label: string }[];
}
export interface CkCue { text: string; start: number; end: number; words: CkWord[] }

const REF = /^([\w-]{1,40})\/([\w-]{1,40})$/;

/** Words grouped into short caption lines, the way short clips show them: a few words at a time, a new line after a pause. */
export function captionCues(words: readonly CkWord[], maxWords = 3, maxGap = 0.6, maxChars = 22): CkCue[] {
  const cues: CkCue[] = [];
  let cur: CkWord[] = [];
  const flush = () => {
    if (!cur.length) return;
    cues.push({ text: cur.map(w => w.w).join(" "), start: cur[0].s, end: Math.max(cur[cur.length - 1].e, cur[0].s + 0.2), words: cur });
    cur = [];
  };
  for (const w of words) {
    const text = String(w.w ?? "").trim();
    if (!text) continue;
    const word = { s: Number(w.s) || 0, e: Number(w.e) || 0, w: text };
    const last = cur[cur.length - 1];
    const chars = cur.reduce((n, x) => n + x.w.length + 1, 0) + text.length;
    if (last && (cur.length >= maxWords || word.s - last.e > maxGap || chars > maxChars)) flush();
    cur.push(word);
    if (/[.!?…]$/.test(text)) flush();                  // a sentence ends: the line ends with it
  }
  flush();
  // a line never runs over the next one
  for (let i = 0; i < cues.length - 1; i++) cues[i].end = Math.min(cues[i].end, cues[i + 1].start);
  return cues;
}

/** Opens ClipKontrast clip `ref` ("<video id>/<clip id>") in the project that is open now. True when it was opened. */
export async function openClipKontrastClip(ref: string): Promise<boolean> {
  const m = REF.exec(ref || "");
  if (!m) return false;
  toast.info("Opening your clip", "Getting it ready in Studio. A long clip takes a few seconds.");
  let bundle: CkBundle;
  try {
    const r = await fetch(`/api/jobs/${m[1]}/clips/${m[2]}/studio`, { credentials: "same-origin" });
    const d = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error((d && d.detail) || "ClipKontrast couldn't get the clip ready.");
    bundle = d as CkBundle;
  } catch (e) {
    toast.error("Couldn't open the clip", e instanceof Error ? e.message : String(e));
    return false;
  }
  const store = useProjectStore.getState();
  try {
    await store.renameProject((bundle.title || "Clip").slice(0, 80));
    const blob = await (await fetch(bundle.video, { credentials: "same-origin" })).blob();
    const base = (bundle.title || "clip").replace(/[^\w\s-]/g, "").trim().slice(0, 50) || "clip";
    const file = new File([blob], `${base}.mp4`, { type: "video/mp4" });
    const before = new Set(useProjectStore.getState().project.mediaLibrary.items.map(i => i.id));
    const imported = await store.importMedia(file);
    if (!imported.success) throw new Error(imported.error?.message || "The clip couldn't be imported.");
    const media = useProjectStore.getState().project.mediaLibrary.items.find(i => !before.has(i.id));
    if (!media) throw new Error("The clip couldn't be imported.");
    const tracks = useProjectStore.getState().project.timeline.tracks;
    const main = tracks.find(t => t.type === "video" && !t.locked && /main/i.test(t.name)) ?? tracks.find(t => t.type === "video" && !t.locked);
    const placed = await store.placeMediaClip(media.id, main?.id, 0);
    if (!placed.success) await store.addClipToNewTrack(media.id, 0);

    // the captions: word by word, on the Captions track
    for (const cue of captionCues(bundle.words || [])) {
      await store.addSubtitle({
        id: `ck-${crypto.randomUUID()}`, text: cue.text, startTime: cue.start, endTime: cue.end,
        words: cue.words.map(w => ({ text: w.w, startTime: w.s, endTime: w.e })), animationStyle: "word-highlight",
      });
    }
    // the big text, where the clip had it, for the whole clip
    if (bundle.hook && bundle.hook.trim()) {
      const dur = Math.max(0.5, bundle.duration || 5);
      const hook = bundle.hook.trim();
      // on the Titles track when there is one free, else a track of its own
      const titles = useProjectStore.getState().project.timeline.tracks.find(t => /title/i.test(t.name) && !t.locked && !t.clips.length);
      const make = (trackId: string) => useProjectStore.getState().createTextClip(trackId, 0, hook, dur, {
        fontSize: 64, fontWeight: 800, color: "#111111", backgroundColor: "#FFFFFF",
      });
      const created = (titles && await insertTimelineOverlay(0, dur, make, titles.id)) || await insertTimelineOverlay(0, dur, make);
      if (created && bundle.hook_y > 0 && bundle.hook_y < 1) {
        useProjectStore.getState().updateTextTransform(created.id, { position: { x: 0.5, y: bundle.hook_y } });
      }
    }
    // the loudest moments, as markers to edit around
    for (const mk of bundle.markers || []) store.addMarker(mk.t, mk.label || "Hype", "#C6F432");
    toast.success("Your clip is ready to edit", "The captions and the big text are layers: click one to change it.");
    return true;
  } catch (e) {
    toast.error("Couldn't open the clip", e instanceof Error ? e.message : String(e));
    return false;
  }
}
