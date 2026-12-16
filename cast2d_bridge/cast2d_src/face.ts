// Faces and face effects, drawn with the eyes, brows and mouths of toon.ts, placed on the head by
// its turn angle so the same face works from the front, in 3/4 and in profile.
import { INK, Pen, TONGUE, eye, mouth, taper, type EyeK, type MouthK } from "./toon";

export type Eye = EyeK | "wink" | "heart" | "star" | "x" | "shiny";
export type Face = { eyes: Eye; mouth: MouthK; brows?: "flat" | "up" | "down" | "worried" | "one" | "none"; extras?: string[] };

// [inner, outer] brow offsets in u, + = down
const BROWS = { flat: [0, -1], up: [-6, -5], down: [5, -3], worried: [-5, 2], one: [-1, -1], none: null } as const;

const star = (p: Pen, x: number, y: number, r: number) =>
  p.poly(Array.from({ length: 10 }, (_, i) => { const a = (i * Math.PI) / 5 - Math.PI / 2, k = i % 2 ? r * 0.45 : r; return [x + Math.cos(a) * k, y + Math.sin(a) * k] as [number, number]; }), "#ffd23f", r * 0.22);
const heart = (p: Pen, x: number, y: number, r: number) =>
  p.poly(Array.from({ length: 24 }, (_, i) => { const t = (i / 24) * Math.PI * 2; return [x + (r / 16) * 16 * Math.sin(t) ** 3, y - (r / 16) * (13 * Math.cos(t) - 5 * Math.cos(2 * t) - 2 * Math.cos(3 * t) - Math.cos(4 * t))] as [number, number]; }), "#ef4d6a", r * 0.2);

const oneEye = (p: Pen, kind: Eye, x: number, y: number, u: number, side: number, skin: string) => {
  switch (kind) {
    case "heart": heart(p, x, y, 10 * u); break;
    case "star": star(p, x, y, 12 * u); break;
    case "x": p.stroke([[x - 6 * u, y - 6 * u], [x + 6 * u, y + 6 * u]], 3.8 * u); p.stroke([[x - 6 * u, y + 6 * u], [x + 6 * u, y - 6 * u]], 3.8 * u); break;
    case "shiny": p.ell(x, y, 8 * u, 10 * u, INK, 0); p.dot(x - 2.6 * u, y - 4 * u, 3 * u, "#fff"); p.dot(x + 3 * u, y + 3.4 * u, 1.5 * u, "#fff"); break;
    case "wink": eye(p, side < 0 ? "dot" : "squeeze", x, y, u, side, 0, skin); break;
    default: eye(p, kind, x, y, u, side, 0, skin);
  }
};

/** R = head radius, yaw = how far the head is turned (0 = to the camera). Call inside a head clip. */
export const drawFace = (p: Pen, R: number, f: Face, yaw: number, pitch: number, blink: number, skin: string, t: number) => {
  const g = p.g, u = (2 * R) / 100, ex = f.extras ?? [];
  const fy = pitch * R * 0.4;
  const reach = 0.94 - 0.24 * Math.abs(Math.sin(yaw)); // keep the features on the head in profile
  const at = (angle: number, y: number, base: number, fn: () => void) => {
    const c = Math.cos(angle);
    if (c < 0.12) return;
    g.save();
    g.translate(R * Math.sin(angle) * reach, y);
    g.scale(Math.max(0.45, c / base), 1);
    fn();
    g.restore();
  };
  const closes = blink > 0.5 && ["dot", "small", "lid", "shock", "shiny"].includes(f.eyes);
  const kind: Eye = closes ? "dash" : f.eyes;
  const big = kind === "shock" || kind === "shockHalf";
  const spread = big ? 0.3 : 0.28;
  for (const side of [-1, 1]) {
    at(yaw + side * spread, fy, Math.cos(spread), () => {
      if (ex.includes("blush")) { g.fillStyle = "rgba(232,110,120,0.45)"; g.beginPath(); g.ellipse(side * 9 * u, 11 * u, 8 * u, 5 * u, 0, 0, 7); g.fill(); }
      oneEye(p, kind, 0, 0, u, side, skin);
      const b = f.brows ?? "flat", off = BROWS[b];
      if (off) {
        const lift = b === "one" && side > 0 ? -7 * u : 0;
        const by = -(big ? 24 : 19) * u + lift;
        taper(p, [-side * 9 * u, by + off[0] * u], [side * 9 * u, by + off[1] * u], 5.4 * u, 2.6 * u);
      }
      if (ex.includes("tear")) {
        const fall = ((t * 3 + (side > 0 ? 8 : 0)) % 16) * u;
        p.ell(side * 3 * u, 9 * u + fall, 3.4 * u, 5.2 * u, "#9fd4ff", 1.6 * u);
      }
    });
  }
  at(yaw, fy + 21 * u, 1, () => mouth(p, f.mouth, 0, 0, u * 1.12));
};

/** Sweat, anger mark, sparkles, sleep letters, impact lines: around the head, animated by the frame. */
export const drawFaceFx = (p: Pen, R: number, f: Face, t: number) => {
  const g = p.g, u = (2 * R) / 100, ex = f.extras ?? [];
  if (ex.includes("sweat")) { const d = ((t % 24) / 24) * 16 * u; p.ell(46 * u, -22 * u + d, 4 * u, 7 * u, "#9fd4ff", 2.2 * u); }
  if (ex.includes("vein")) {
    const k = 1 + 0.18 * Math.sin(t * 0.8);
    for (const [a, b] of [[-1, -1], [1, -1], [-1, 1], [1, 1]]) p.stroke([[44 * u + a * 2 * u * k, -44 * u + b * 9 * u * k], [44 * u + a * 2 * u * k, -44 * u + b * 2 * u * k], [44 * u + a * 9 * u * k, -44 * u + b * 2 * u * k]], 3 * u, "#d92f3a");
  }
  if (ex.includes("sparkle")) for (const [x, y, ph] of [[58, -44, 0], [-60, -18, 2], [52, 14, 4]] as const) { const k = 0.6 + 0.4 * Math.sin(t * 0.35 + ph); star(p, x * u, y * u, 7 * u * k); }
  if (ex.includes("zzz")) { g.fillStyle = "#e8f2ff"; g.strokeStyle = INK; g.lineWidth = 2.4 * u; for (let i = 0; i < 3; i++) { const k = ((t / 40 + i / 3) % 1); g.font = `bold ${(8 + 12 * k) * u}px sans-serif`; const x = (40 + 24 * k) * u, y = -(30 + 40 * k) * u; g.strokeText("z", x, y); g.fillText("z", x, y); } }
  if (ex.includes("lines")) for (const a of [-2.55, -2.1, -1.57, -1.04, -0.59]) p.stroke([[Math.cos(a) * R * 1.55, Math.sin(a) * R * 1.55], [Math.cos(a) * R * 1.95, Math.sin(a) * R * 1.95]], 4 * u);
  if (ex.includes("question")) { g.fillStyle = "#ffd23f"; g.strokeStyle = INK; g.lineWidth = 5 * u; g.font = `bold ${30 * u}px sans-serif`; const y = -R * 1.25 + Math.sin(t * 0.2) * 4 * u; g.strokeText("?", 34 * u, y); g.fillText("?", 34 * u, y); }
};
export { TONGUE };
