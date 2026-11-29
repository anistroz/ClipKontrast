/* ClipKontrast badges, drawn as enamel pins: flat colour, a metal edge, a shape of their own. The metal says how hard a
   badge is to get, the same everywhere: bronze, silver, gold, black. Used by the Earn page (levels, badges, the leaderboard).
   CKB.level("starter" | "silver" | "gold" | "elite") and CKB.ach(badge key) return an <svg> as text. */
(function () {
const LIME = "#C6F432", INK = "#1A2100", DARK = "#1C1612", CREAM = "#F5EFEA", FLAME = "#FF7A1A";
// metal = how hard it is to get. Each is a flat edge colour and a slightly darker line inside it, like a stamped pin.
const M = {bronze: ["#C98552", "#8E5630"], silver: ["#D3D8DE", "#8F98A3"], gold: ["#EDBB45", "#A87A12"], black: ["#2A231F", LIME]};
const F = "Geist,Arial,sans-serif";
const txt = (x, y, s, size, fill, w = 800, ls = -0.5) => `<text x="${x}" y="${y}" text-anchor="middle" font-family="${F}" font-weight="${w}" font-size="${size}" letter-spacing="${ls}" fill="${fill}">${s}</text>`;
// a pin: the shape filled with enamel, a thick metal edge, and a thin stamped line just inside the edge
const pin = (d, metal, fill, inner = "") => `<path d="${d}" fill="${fill}" stroke="${M[metal][0]}" stroke-width="7" stroke-linejoin="round"/>${inner}<path d="${d}" fill="none" stroke="${M[metal][1]}" stroke-width="1.5" stroke-linejoin="round" transform="translate(60 60) scale(.9) translate(-60 -60)" opacity=".9"/>`;
const svg = (body, vb = "0 0 120 120") => `<svg viewBox="${vb}">${body}</svg>`;

// ---- levels: a shield with a name ribbon
const SHIELD = "M60 8 L104 22 V62 C104 92 85 112 60 122 C35 112 16 92 16 62 V22 Z";
function chevrons(n, c) {
  let s = "";
  for (let i = 0; i < n; i++) { const y = 70 - (n - 1) * 9 + i * 18; s += `<path d="M38 ${y} L60 ${y - 14} L82 ${y}" fill="none" stroke="${c}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>`; }
  return s;
}
function ribbon(label, metal) {
  const [a] = M[metal], fg = metal === "black" ? LIME : DARK;
  return `<path d="M10 100 h100 l-8 10 l8 10 h-100 l8 -10 Z" fill="${a}" stroke="${metal === "black" ? LIME : M[metal][1]}" stroke-width="1.5"/>${txt(60, 114, label, 10.5, fg, 800, 1.6)}`;
}
const LEVELS = [
  ["Bronze", "bronze", "Every new clipper", "Live campaigns", chevrons(1, M.bronze[0])],
  ["Silver", "silver", "Approved for premium", "₹50 / 1K on premium", chevrons(2, M.silver[0])],
  ["Gold", "gold", "3 clips past 50K in a month", "₹75 / 1K on premium", chevrons(3, M.gold[0])],
  ["Elite", "black", "One of 25 · a clip past 5 lakh", "₹100 / 1K on premium",
    `<path d="M60 34 L80 52 L60 84 L40 52 Z" fill="${LIME}"/><path d="M40 52 H80 M60 34 L52 52 L60 84 L68 52 Z" fill="none" stroke="${DARK}" stroke-width="2"/>`]];
const level = (l) => svg(pin(SHIELD, l[1], DARK, `<g transform="translate(0 -6)">${l[4]}</g>`) + ribbon(l[0].toUpperCase(), l[1]), "0 0 120 126");

// ---- achievements: each its own shape
function seal(r1, r2, n) { let p = ""; for (let i = 0; i < n * 2; i++) { const a = Math.PI * i / n - Math.PI / 2, r = i % 2 ? r2 : r1; p += (i ? "L" : "M") + (60 + r * Math.cos(a)).toFixed(1) + " " + (60 + r * Math.sin(a)).toFixed(1); } return p + "Z"; }
const ACH = [
  ["approved", "Approved", "Approved for premium", "bronze", () => pin(seal(52, 45, 16), "bronze", DARK,
    `<path d="M41 61 L54 74 L80 46" fill="none" stroke="${LIME}" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>`)],
  ["first_clip", "First clip", "A clip paid for", "bronze", () => pin("M22 32 h76 a6 6 0 0 1 6 6 v13 a9 9 0 0 0 0 18 v13 a6 6 0 0 1 -6 6 h-76 a6 6 0 0 1 -6 -6 v-13 a9 9 0 0 0 0 -18 v-13 a6 6 0 0 1 6 -6 Z", "bronze", CREAM,
    `<path d="M70 38 V82" stroke="${DARK}" stroke-width="2" stroke-dasharray="4 4"/><path d="M32 47 L54 60 L32 73 Z" fill="${DARK}"/>${txt(84, 66, "01", 15, DARK, 900, -.5)}`)],
  ["viral", "First viral", "A clip past 1 lakh", "silver", () => pin("M60 10 C68 28 94 40 94 72 A34 34 0 0 1 26 72 C26 56 34 46 43 38 C43 50 49 57 56 59 C50 42 53 26 60 10 Z", "silver", FLAME,
    `<path d="M60 58 C66 66 76 72 76 84 A16 16 0 0 1 44 84 C44 74 54 68 60 58 Z" fill="${CREAM}"/>${txt(60, 92, "1L", 15, DARK, 900, -1)}`)],
  ["hattrick", "Hat-trick", "3 clips past 1 lakh in a month", "silver", () => pin("M14 60 a26 26 0 0 1 26 -26 h40 a26 26 0 0 1 0 52 h-40 a26 26 0 0 1 -26 -26 Z", "silver", DARK,
    [36, 60, 84].map(x => `<path d="M${x + 4} 42 L${x - 7} 62 H${x + 1} L${x - 3} 78 L${x + 9} 56 H${x + 1} Z" fill="${LIME}"/>`).join(""))],
  ["lakh5", "5 lakh", "A clip past 5 lakh", "gold", () => pin("M60 8 C78 20 84 42 80 70 L92 84 V98 L76 90 H44 L28 98 V84 L40 70 C36 42 42 20 60 8 Z", "gold", CREAM,
    `<circle cx="60" cy="42" r="10" fill="${DARK}"/><circle cx="60" cy="42" r="5" fill="${LIME}"/>${txt(60, 80, "5L", 18, DARK, 900, -1)}<path d="M50 96 L60 114 L70 96 Z" fill="${FLAME}"/>`)],
  ["top10", "Top 10", "In a week's top 10", "gold", () => pin("M30 18 H90 V48 A30 30 0 0 1 68 77 V88 H80 V104 H40 V88 H52 V77 A30 30 0 0 1 30 48 Z", "gold", DARK,
    `${txt(60, 58, "10", 28, LIME, 900, -1.5)}<path d="M30 28 H18 A12 12 0 0 0 30 52" fill="none" stroke="${M.gold[0]}" stroke-width="6"/><path d="M90 28 H102 A12 12 0 0 1 90 52" fill="none" stroke="${M.gold[0]}" stroke-width="6"/>`)],
  ["million", "1M club", "A clip past 10 lakh", "black", () => pin("M14 38 L36 56 L60 22 L84 56 L106 38 L98 96 H22 Z", "black", LIME,
    `<rect x="23" y="76" width="74" height="19" fill="${DARK}"/>${txt(60, 89.5, "1M CLUB", 9.5, LIME, 800, 1)}<circle cx="60" cy="54" r="6" fill="${DARK}"/><circle cx="38" cy="66" r="4" fill="${DARK}"/><circle cx="82" cy="66" r="4" fill="${DARK}"/>`)],
  ["elite", "Elite", "One of 25", "black", () => pin("M60 10 L104 50 L60 112 L16 50 Z", "black", LIME,
    `<path d="M16 50 H104 M60 10 L44 50 L60 112 L76 50 Z" fill="none" stroke="${DARK}" stroke-width="2.5"/>`)]];
const ach = k => svg(ACH.find(a => a[0] === k)[4]());


  const BY_LEVEL = {starter: LEVELS[0], silver: LEVELS[1], gold: LEVELS[2], elite: LEVELS[3]};
  const METAL = {approved: "bronze", first_clip: "bronze", viral: "silver", hattrick: "silver", lakh5: "gold", top10: "gold", million: "black", elite: "black"};
  window.CKB = {
    level: k => level(BY_LEVEL[k] || LEVELS[0]),
    ach: k => ACH.some(a => a[0] === k) ? ach(k) : "",
    metal: k => METAL[k] || "bronze",
    name: k => (BY_LEVEL[k] || LEVELS[0])[0],
  };
})();
