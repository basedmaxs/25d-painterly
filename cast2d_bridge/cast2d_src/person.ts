// The toon.ts character (Pen, superellipse head, thick-thin ink, bean torso, single-stroke limbs with
// ink-dot hands) over the 3D skeleton, so it can turn, walk, sit and act. Design space: feet at y = 975.
import {
  Pen, INK, SKIN, SH_SKIN, SH_CLOTH, mul, mix, rad, curve, ellPts, blobPts, headBlob, thickAngle, footStroke, type Blob,
} from "./toon";
import { drawFace, drawFaceFx, type Face } from "./face";
import { BODY, view, type Size, type Skeleton, type V } from "./skeleton";

export type Hat =
  | "cap" | "hardhat" | "straw" | "peci" | "hijab" | "crown" | "chef" | "nurse" | "police" | "cowboy" | "pirate"
  | "wizard" | "turban" | "pharaoh" | "viking" | "knight" | "roman" | "ninja" | "beanie" | "tophat" | "bandana"
  | "samurai" | "firefighter" | "astronaut" | "pilot" | "judge" | "fedora" | "jester" | "cone" | "hood" | "bearskin" | "sailor" | "flower";
export type Hair = "short" | "bob" | "long" | "bun" | "pigtails" | "curly" | "spiky" | "none";
export type Item = "spear" | "shield" | "sword" | "staff" | "broom" | "wrench" | "book" | "flask" | "cane" | "scepter" | "ladle" | "pitchfork"
  | "fan" | "magnifier" | "gavel" | "lantern" | "buoy" | "letter" | "bow";

/** Everything a character wears. */
export type Wear = {
  size?: Size;
  body: string; // shirt / coat / robe colour
  legs?: string; // leg colour (default ink)
  skin?: string; // head and hands (default the toon.ts skin)
  shoes?: string;
  hair?: Hair; hairColor?: string;
  hat?: Hat; hatColor?: string; trim?: string;
  robe?: string; // long garment from the waist to the ankles
  skirt?: string; // to the knees
  cape?: string;
  apron?: string; tie?: string; towel?: string; sash?: string; belt?: string; buttons?: string;
  armor?: string; stripes?: string; lapels?: string; badge?: string;
  beard?: string; moustache?: string; glasses?: boolean; shades?: boolean;
  left?: Item; right?: Item; // carried in the screen-left / screen-right hand
  wraps?: string; // bandages round body and head
  face?: Partial<Face>; // a resting face for this character
};

type P2 = [number, number];
const two = Math.PI * 2;
const hex = (c: string) => (c.length === 4 ? `#${c[1]}${c[1]}${c[2]}${c[2]}${c[3]}${c[3]}` : c);
const darker = (c: string) => mul(hex(c), SH_CLOTH);
const skinShade = (c: string) => mul(hex(c), SH_SKIN);

export type Look = {
  bones?: boolean; face: Face; blink?: number; yaw: number; headYaw?: number; headPitch?: number; headRoll?: number;
  t?: number; // frame, for the moving effects
};

export const drawPerson = (g: CanvasRenderingContext2D, o: Wear, sk: Skeleton, look: Look) => {
  const p = new Pen(g);
  const size = o.size ?? "adult", B = BODY[size], R = B.head, t = look.t ?? 0;
  const yaw = look.yaw, c = Math.cos(yaw), s = Math.sin(yaw);
  const P = (q: V): V => { const v = view(q, yaw); return [300 + v[0], 975 - v[1], v[2]]; };
  const pelvis = P(sk.pelvis), neck = P(sk.neck), head = P(sk.head);
  const back = c < -0.25;
  const u = R / 50; // toon.ts unit: 1 % of the head width
  const light = rad(-120), thick = thickAngle(light), ow = 5 * u;
  const skin = o.skin ?? SKIN;
  const body = hex(o.body);
  const legCol = o.legs ? mix(hex(o.legs), INK, 0.4) : mix("#3b3f52", INK, 0.55);
  const armCol = mix(o.armor ? hex(o.armor) : body, INK, 0.4);
  const width = B.width * Math.hypot(c, s * 0.74);
  const up = [neck[0] - pelvis[0], neck[1] - pelvis[1]];
  const spin = Math.atan2(up[0], -up[1]);
  const h = Math.hypot(up[0], up[1]);
  const fill = (pts: P2[], col: string, w = ow * 0.85) => { p.gradFill(pts, hex(col), darker(col), light); p.poly(pts, null, w); };
  const felt = (pts: P2[], col: string, r: number, w = ow * 0.85) => { p.shadedFill(pts, hex(col), darker(col), light, r, 0.35); p.poly(pts, null, w); };
  const disc = (x: number, y: number, a: number, b: number, col: string, w = ow * 0.8) => felt(ellPts(x, y, a, b) as P2[], col, Math.max(a, b), w);
  const stick = (a: P2, b: P2, w: number, col: string) => { p.stroke([a, b], w + 2 * u * 2, INK); p.stroke([a, b], w, col); };

  // ---------------- things in the hands ----------------
  const item = (kind: Item | undefined, hx: number, hy: number, out: number) => {
    if (!kind) return;
    const floor = 970;
    switch (kind) {
      case "spear": stick([hx, hy - R * 4.5], [hx, floor], 5 * u, "#8a5a34"); fill([[hx, hy - R * 4.5 - 30 * u], [hx + 9 * u, hy - R * 4.5 - 9 * u], [hx, hy - R * 4.5 + 2 * u], [hx - 9 * u, hy - R * 4.5 - 9 * u]], "#c9d2dd"); break;
      case "staff": stick([hx, hy - R * 2.1], [hx, floor], 5 * u, "#8a5a34"); disc(hx, hy - R * 2.1 - 8 * u, 10 * u, 10 * u, "#8fd0f5"); break;
      case "broom": stick([hx, hy - R * 1.35], [hx, floor - 50], 4.5 * u, "#8a5a34"); fill([[hx - 7 * u, floor - 55], [hx + 7 * u, floor - 55], [hx + 18 * u, floor], [hx - 18 * u, floor]], "#e3b85a"); break;
      case "pitchfork": stick([hx, hy - R * 1.95], [hx, floor], 4.5 * u, "#8a5a34"); for (const d of [-11, 0, 11]) stick([hx + d * u, hy - R * 1.95 - 24 * u], [hx + d * u, hy - R * 1.95], 3 * u, "#aeb8c2"); stick([hx - 11 * u, hy - R * 1.95], [hx + 11 * u, hy - R * 1.95], 3 * u, "#aeb8c2"); break;
      case "cane": if (hy < 560) stick([hx - out * 10 * u, floor], [hx + out * 60 * u, floor], 4 * u, "#8a5a34"); else stick([hx, hy], [hx + out * 10 * u, floor], 4 * u, "#8a5a34"); break; // a raised hand lets go of it
      case "scepter": stick([hx, hy - R * 1.35], [hx, hy + 17 * u], 4.5 * u, "#e8b830"); disc(hx, hy - R * 1.35 - 8 * u, 9 * u, 9 * u, "#e0353f"); break;
      case "ladle": stick([hx, hy - 40 * u], [hx, hy + 5 * u], 3.6 * u, "#c9d2dd"); disc(hx, hy - 44 * u, 10 * u, 7 * u, "#c9d2dd"); break;
      case "wrench": stick([hx, hy - 38 * u], [hx, hy + 14 * u], 6 * u, "#aeb8c2"); p.arc(hx, hy - 47 * u, 10 * u, 10 * u, -60, 240, 9 * u); p.arc(hx, hy - 47 * u, 10 * u, 10 * u, -55, 235, 5 * u, "#aeb8c2"); break;
      case "sword": stick([hx, hy - 4 * u], [hx, hy + 16 * u], 5.5 * u, "#8a5a34"); fill([[hx - 5 * u, hy - 6 * u], [hx + 5 * u, hy - 6 * u], [hx + 4 * u, hy - 66 * u], [hx, hy - 76 * u], [hx - 4 * u, hy - 66 * u]], "#dfe6ee"); stick([hx - 13 * u, hy - 6 * u], [hx + 13 * u, hy - 6 * u], 4 * u, "#e8b830"); break;
      case "book": fill([[hx - 16 * u, hy - 20 * u], [hx + 16 * u, hy - 20 * u], [hx + 16 * u, hy + 18 * u], [hx - 16 * u, hy + 18 * u]], o.trim ?? "#b0402f"); p.stroke([[hx - 9 * u, hy - 20 * u], [hx - 9 * u, hy + 18 * u]], 2.4 * u); p.dot(hx + 4 * u, hy - 2 * u, 4 * u, "#e8b830"); break;
      case "flask": fill([[hx - 5 * u, hy - 27 * u], [hx + 5 * u, hy - 27 * u], [hx + 5 * u, hy - 13 * u], [hx + 16 * u, hy + 8 * u], [hx - 16 * u, hy + 8 * u], [hx - 5 * u, hy - 13 * u]], "#dff4ff"); p.poly([[hx - 10 * u, hy - 3 * u], [hx + 10 * u, hy - 3 * u], [hx + 14 * u, hy + 6 * u], [hx - 14 * u, hy + 6 * u]], "#57d16a", 0); p.dot(hx + 2 * u, hy - 34 * u - (t % 20) * u * 0.5, 2.4 * u, "#57d16a"); break;
      case "shield": fill([[hx - 25 * u, hy - 40 * u], [hx + 25 * u, hy - 40 * u], [hx + 23 * u, hy + 27 * u], [hx, hy + 42 * u], [hx - 23 * u, hy + 27 * u]], o.trim ?? "#c4303a", ow); stick([hx, hy - 32 * u], [hx, hy + 33 * u], 4 * u, "#e8b830"); stick([hx - 18 * u, hy - 5 * u], [hx + 18 * u, hy - 5 * u], 4 * u, "#e8b830"); disc(hx, hy - 5 * u, 8 * u, 8 * u, "#e8b830"); break;
      case "fan": fill([[hx, hy + 4 * u], ...Array.from({ length: 9 }, (_, i) => { const a = Math.PI * (1.12 + i * 0.095); return [hx + Math.cos(a) * 34 * u, hy + Math.sin(a) * 34 * u] as P2; })], "#e86a7a"); for (let i = 1; i < 8; i += 2) { const a = Math.PI * (1.12 + i * 0.095); p.stroke([[hx, hy + 4 * u], [hx + Math.cos(a) * 32 * u, hy + Math.sin(a) * 32 * u]], 1.4 * u); } break;
      case "magnifier": stick([hx, hy + 8 * u], [hx + out * 8 * u, hy - 14 * u], 5 * u, "#8a5a34"); p.ell(hx + out * 14 * u, hy - 28 * u, 16 * u, 16 * u, "rgba(190,230,255,0.55)", ow); break;
      case "gavel": stick([hx, hy + 8 * u], [hx + out * 14 * u, hy - 26 * u], 4.5 * u, "#8a5a34"); fill([[hx + out * 2 * u, hy - 37 * u], [hx + out * 24 * u, hy - 23 * u], [hx + out * 17 * u, hy - 13 * u], [hx - out * 5 * u, hy - 27 * u]], "#a9713f"); break;
      case "lantern": p.arc(hx, hy + 6 * u, 8 * u, 8 * u, 180, 360, 3 * u); fill([[hx - 12 * u, hy + 6 * u], [hx + 12 * u, hy + 6 * u], [hx + 10 * u, hy + 36 * u], [hx - 10 * u, hy + 36 * u]], "#3b3f52"); p.ell(hx, hy + 21 * u, (6 + Math.sin(t * 0.5)) * u, 10 * u, "#ffd23f", 0); break;
      case "buoy": p.ell(hx, hy + 6 * u, 26 * u, 26 * u, null, 17 * u); p.ell(hx, hy + 6 * u, 26 * u, 26 * u, null, 11 * u); p.arc(hx, hy + 6 * u, 26 * u, 26 * u, 0, 360, 10 * u, "#f4f2ee"); for (const a of [0, 90, 180, 270]) p.arc(hx, hy + 6 * u, 26 * u, 26 * u, a, a + 40, 10 * u, "#e0353f"); break;
      case "letter": fill([[hx - 18 * u, hy - 14 * u], [hx + 18 * u, hy - 14 * u], [hx + 18 * u, hy + 10 * u], [hx - 18 * u, hy + 10 * u]], "#f8f4e6"); p.stroke([[hx - 18 * u, hy - 14 * u], [hx, hy], [hx + 18 * u, hy - 14 * u]], 2.4 * u); break;
      case "bow": p.arc(hx - out * 18 * u, hy, 30 * u, 52 * u, out > 0 ? -70 : 110, out > 0 ? 70 : 250, 9 * u); p.arc(hx - out * 18 * u, hy, 30 * u, 52 * u, out > 0 ? -68 : 112, out > 0 ? 68 : 248, 5 * u, "#8a5a34"); p.stroke([[hx - out * 8 * u, hy - 49 * u], [hx - out * 8 * u, hy + 49 * u]], 1.4 * u); break;
    }
  };

  // ---------------- limbs ----------------
  const arm = (i: 0 | 1) => {
    const sh = P(sk.shoulders[i]), el = P(sk.elbows[i]), hd = P(sk.hands[i]);
    const line = curve([sh[0], sh[1]], [el[0], el[1]], [hd[0], hd[1]], 14);
    const w = (size === "stout" ? 6 : 5.4) * u;
    p.stroke(line, w + 3.4 * u, INK);
    p.stroke(line, w, o.wraps ? hex(o.wraps) : armCol);
    item(i ? o.right : o.left, hd[0], hd[1], i ? 1 : -1);
    p.dot(hd[0], hd[1], 7 * u);
    p.dot(hd[0], hd[1], 5.2 * u, o.wraps ? hex(o.wraps) : skin);
  };

  // ---------------- behind ----------------
  if (o.cape && !back) fill([[neck[0] - width * 0.42, neck[1] + 10], [neck[0] + width * 0.42, neck[1] + 10], [pelvis[0] + width * 0.82 - s * 50, 918], [pelvis[0] - width * 0.82 - s * 50, 918]], o.cape, ow);
  const inFront = ([0, 1] as const).map((i) => P(sk.hands[i])[2] > -18);
  ([0, 1] as const).forEach((i) => { if (!inFront[i]) arm(i); });

  // ---------------- legs: far one first ----------------
  const order = (P(sk.feet[0])[2] < P(sk.feet[1])[2] ? [0, 1] : [1, 0]) as (0 | 1)[];
  for (const i of order) {
    const hip = P(sk.hips[i]), knee = P(sk.knees[i]), foot = P(sk.feet[i]);
    p.stroke(curve([hip[0], hip[1]], [knee[0], knee[1]], [foot[0], foot[1] - 8], 14), 5.8 * u + 1.6 * u, INK);
    p.stroke(curve([hip[0], hip[1]], [knee[0], knee[1]], [foot[0], foot[1] - 8], 14), 5.8 * u, o.wraps ? hex(o.wraps) : legCol);
    const dir = Math.abs(s) > 0.3 ? Math.sign(s) : i ? 1 : -1;
    footStroke(p, [foot[0] - dir * 3 * u, foot[1] - 4 * u], [foot[0] + dir * (11 + Math.abs(s) * 4) * u, foot[1] - 3.5 * u], 7.5 * u, o.shoes ?? "#5a3b2a");
  }

  // ---------------- long garments ----------------
  const waist = pelvis[1] - h * 0.22;
  const hang = (col: string, hemY: number, flare: number) => {
    const kx = (P(sk.knees[0])[0] + P(sk.knees[1])[0]) / 2 - s * 6 * u;
    const pts: P2[] = [[pelvis[0] - width * 0.42, waist], [pelvis[0] + width * 0.42, waist], [kx + width * flare, hemY], [kx, hemY + 5 * u], [kx - width * flare, hemY]];
    fill(pts, col, ow);
    p.stroke([[pelvis[0] + s * width * 0.3, waist + 20 * u], [kx + s * width * flare * 0.55, hemY - 2 * u]], 1.6 * u);
    if (o.trim && o.robe) p.stroke([[kx - width * flare * 0.96, hemY - 9 * u], [kx, hemY - 5 * u], [kx + width * flare * 0.96, hemY - 9 * u]], 3.2 * u, "#e8b830");
  };
  const seated = sk.knees[0][2] > B.thigh * 0.6 && sk.pelvis[1] < B.hip * 0.8;
  if (o.robe) hang(o.robe, seated ? 950 : 942, 0.66);
  if (o.skirt) hang(o.skirt, P(sk.knees[0])[1] + (seated ? 34 : 6), 0.64);

  // ---------------- torso ----------------
  g.save();
  g.translate(pelvis[0], pelvis[1]);
  g.rotate(spin);
  const w = width / 2;
  const T: Blob = { a: w, b: h * 0.565, nTop: 2.15, nBot: 2.7, egg: size === "stout" ? 0.16 : 0.11, asym: 0.05 * s, rot: 0, noise: 0.006, seed: 8 };
  const tp = blobPts(0, -h * 0.435, T) as P2[];
  p.gradFill(tp, body, darker(body), light);
  p.clip(tp, () => {
    const mid = s * w * 0.66; // the front centre line
    const band = (y: number, th: number, col: string) => p.band([[-w * 1.4, y], [mid, y + 6], [w * 1.4, y]], hex(col), th, 1.8 * u);
    if (o.armor) { p.poly([[-w * 1.3, -h * 1.2], [w * 1.3, -h * 1.2], [w * 1.3, -h * 0.24], [-w * 1.3, -h * 0.24]], hex(o.armor), 3 * u); for (const k of [0.76, 0.6, 0.44]) p.stroke([[-w, -h * k], [mid, -h * k + 9], [w, -h * k]], 2.4 * u); }
    if (o.stripes) { band(-h * 0.45, 8 * u, o.stripes); band(-h * 0.2, 8 * u, o.stripes); }
    if (o.wraps) { p.poly([[-w * 1.3, -h * 1.2], [w * 1.3, -h * 1.2], [w * 1.3, h * 0.3], [-w * 1.3, h * 0.3]], hex(o.wraps), 0); for (let i = 0; i < 9; i++) { const y = -h + i * h * 0.14; p.stroke([[-w * 1.2, y + (i % 2) * 14], [w * 1.2, y + ((i + 1) % 2) * 14]], 2 * u); } }
    if (back) {
      p.stroke([[mid, -h * 0.9], [mid * 0.4, h * 0.05]], 2 * u);
      p.stroke([[-w * 0.5, -h * 0.96], [0, -h * 0.9], [w * 0.5, -h * 0.96]], 2.6 * u);
    } else {
      if (o.lapels) { p.poly([[mid - w * 0.3, -h * 1.1], [mid + w * 0.3, -h * 1.1], [mid, -h * 0.46]], "#f8f6f0", 2.4 * u); for (const k of [-1, 1]) p.poly([[mid + k * w * 0.3, -h * 1.05], [mid + k * w * 0.5, -h * 0.72], [mid + k * w * 0.04, -h * 0.44]], hex(o.lapels), 2.4 * u); }
      if (o.tie) p.poly([[mid - 4 * u, -h * 0.94], [mid + 4 * u, -h * 0.94], [mid + 3 * u, -h * 0.82], [mid + 7 * u, -h * 0.4], [mid, -h * 0.29], [mid - 7 * u, -h * 0.4], [mid - 3 * u, -h * 0.82]], hex(o.tie), 2.4 * u);
      if (o.buttons) for (const k of [0.66, 0.48, 0.3]) { p.dot(mid, -h * k, 4 * u); p.dot(mid, -h * k, 2.6 * u, hex(o.buttons)); }
      if (o.badge) p.poly([[mid - w * 0.52, -h * 0.72], [mid - w * 0.26, -h * 0.72], [mid - w * 0.29, -h * 0.58], [mid - w * 0.39, -h * 0.52], [mid - w * 0.49, -h * 0.58]], hex(o.badge), 2 * u);
      if (o.apron) { for (const k of [-1, 1]) p.stroke([[mid + k * w * 0.44, -h * 0.62], [mid + k * w * 0.3, -h]], 4 * u, hex(o.apron)); fill([[mid - w * 0.5, -h * 0.62], [mid + w * 0.5, -h * 0.62], [mid + w * 0.74, h * 0.3], [mid - w * 0.74, h * 0.3]], o.apron, 3 * u); p.poly([[mid - w * 0.26, -h * 0.32], [mid + w * 0.26, -h * 0.32], [mid + w * 0.22, -h * 0.08], [mid - w * 0.22, -h * 0.08]], null, 2.2 * u); }
    }
    if (o.sash) { const k = back ? -1 : 1; p.band([[-k * w * 0.85, -h * 0.98], [k * w * 1.0, -h * 0.08]], hex(o.sash), 13 * u, 2 * u); if (!back) for (const f of [0.3, 0.5, 0.7]) p.dot(-w * 0.85 + w * 1.85 * f, -h * 0.98 + h * 0.9 * f, 2.4 * u, "#e8b830"); }
    if (o.belt) {
      band(-h * 0.17, 11 * u, o.belt);
      if (back) for (const k of [-0.45, 0.45]) p.stroke([[w * k, -h * 0.24], [w * k, -h * 0.08]], 4 * u);
      else { p.poly([[mid - 10 * u, -h * 0.23], [mid + 10 * u, -h * 0.23], [mid + 10 * u, -h * 0.08], [mid - 10 * u, -h * 0.08]], "#f2c230", 2.4 * u); p.stroke([[mid - 4 * u, -h * 0.155], [mid + 4 * u, -h * 0.155]], 2 * u); }
    }
    p.stroke([[-w * 0.8, -h * 0.82], [-w * 0.9, -h * 0.45], [-w * 0.84, -h * 0.2]], 3 * u, "rgba(255,255,255,0.28)");
  });
  p.inkRing(tp, ow * 1.05, thick);
  if (o.towel && !back) { const tw: P2[] = [[-w * 0.55 + s * w * 0.2, -h * 0.98], [-w * 0.68 + s * w * 0.2, -h * 0.66], [-w * 0.56 + s * w * 0.2, -h * 0.34]]; p.stroke(tw, 13 * u, INK); p.stroke(tw, 9 * u, hex(o.towel)); }
  g.restore();
  if (o.cape && back) fill([[neck[0] - width * 0.45, neck[1] + 12], [neck[0] + width * 0.45, neck[1] + 12], [pelvis[0] + width * 0.78, 918], [pelvis[0], 930], [pelvis[0] - width * 0.78, 918]], o.cape, ow);

  // ---------------- head ----------------
  g.save();
  g.translate(head[0], head[1]);
  g.rotate((look.headRoll ?? 0) + spin * 0.5);
  const hy = (look.headYaw ?? 0) + yaw;
  const hs = Math.sin(hy), hc = Math.cos(hy), hback = hc < -0.2;
  const H: Blob = { ...headBlob(3, R * 1.02, 1), asym: 0.07 * hs, rot: rad(4) * (hs || 0.4), egg: -0.11 };
  H.b = R * 0.95;
  const hp = blobPts(0, 0, H) as P2[];
  const hairCol = hex(o.hairColor ?? "#3a2a22"), hatCol = hex(o.hatColor ?? o.body);
  const hr = o.hair ?? (o.hat && o.hat !== "astronaut" ? "short" : "none"); // no bald backs under hats

  // behind the head
  if (o.hat === "hijab") { const bp = blobPts(0, R * 0.22, { ...H, a: R * 1.28, b: R * 1.34, egg: 0.14, asym: 0, rot: 0 }) as P2[]; felt(bp, hatCol, R * 1.3, ow); }
  if (o.hat === "hood") { const bp = blobPts(-hs * 8 * u, -R * 0.04, { ...H, a: R * 1.24, b: R * 1.22, egg: 0.06 }) as P2[]; felt(bp, hatCol, R * 1.2, ow); }
  if (o.hat === "judge") for (const k of [-1, 1]) for (let i = 0; i < 5; i++) disc(k * R * (0.92 + 0.04 * i) - hs * R * 0.4, R * (-0.2 + i * 0.3), R * 0.22, R * 0.2, "#eeecf0");
  if (hr === "long" || hr === "bob") { const d = hr === "long" ? 1.34 : 0.76; felt([...(ellPts(-hs * R * 0.16, -R * 0.04, R * 1.14, R * 1.08, 180, 360) as P2[]), [R * 1.1 - hs * R * 0.2, R * d], [0 - hs * R * 0.4, R * (d - 0.14)], [-R * 1.1 - hs * R * 0.2, R * d]], hairCol, R, ow); }
  if (hr === "pigtails") for (const k of [-1, 1]) { const sway = Math.sin(t * 0.35 + k) * 3 * u; disc(k * R * 1.26 * Math.max(0.4, Math.abs(hc)) - hs * R * 0.5 + sway, R * 0.22, R * 0.26, R * 0.42, hairCol); p.dot(k * R * 1.08 * Math.max(0.4, Math.abs(hc)) - hs * R * 0.5, -R * 0.08, 5 * u, "#e0353f"); }
  if (hr === "bun") disc(-hs * R * 0.8, -R * 1.02 + Math.abs(hs) * R * 0.3, R * 0.34, R * 0.3, hairCol);
  if (hr === "curly") for (let i = 0; i < 13; i++) { const a = Math.PI * (0.88 + i * 0.104); disc(Math.cos(a) * R * 1.02 - hs * R * 0.14, Math.sin(a) * R * 0.98, R * 0.24, R * 0.24, hairCol); }

  // head
  p.shadedFill(hp, skin, skinShade(skin), light, R * 1.02);
  if (!hback && Math.abs(hs) > 0.6) p.ell(Math.sign(hs) * R * 0.99, R * 0.14, R * 0.13, R * 0.1, skin, ow * 0.6); // nose in profile
  p.inkRing(hp, ow * 1.05, thick);
  p.clip(hp, () => {
    if (o.hat === "ninja") { p.poly([[-R * 1.3, -R * 1.3], [R * 1.3, -R * 1.3], [R * 1.3, R * 1.3], [-R * 1.3, R * 1.3]], hatCol, 0); if (!hback) p.poly([[-R * 0.8 + hs * R * 0.7, -R * 0.22], [R * 0.8 + hs * R * 0.7, -R * 0.22], [R * 0.74 + hs * R * 0.7, R * 0.2], [-R * 0.74 + hs * R * 0.7, R * 0.2]], skin, 3 * u); }
    if (!hback) drawFace(p, R, o.hat === "ninja" ? { ...look.face, mouth: "dash" } : look.face, hy, look.headPitch ?? 0, look.blink ?? 0, skin, t);
    if (o.hat === "ninja" && !hback) p.poly([[-R * 1.2, R * 0.2], [R * 1.2, R * 0.2], [R * 1.2, R * 1.2], [-R * 1.2, R * 1.2]], hatCol, 2.4 * u);
    if (o.wraps) for (let i = 0; i < 6; i++) { const y = -R * 0.95 + i * R * 0.36; if (i === 2) continue; p.band([[-R * 1.3, y + (i % 2) * R * 0.14], [R * 1.3, y + ((i + 1) % 2) * R * 0.14]], hex(o.wraps), R * 0.24, 1.8 * u); }
  });

  // hair: the whole head minus the face opening, which slides round as the head turns
  const covered = o.hat === "hijab" || o.hat === "ninja" || o.hat === "pharaoh" || o.hat === "hood" || o.wraps;
  if (!covered && hr !== "none") {
    const open = hback ? [] : (ellPts(hs * R * 0.66, R * 0.42, R * (1.16 - 0.24 * Math.abs(hs)), R * 1.04) as P2[]);
    g.save();
    p.path(hp, true); g.clip();
    g.beginPath(); g.rect(-R * 1.5, -R * 1.5, R * 3, R * (hback ? 2.2 : 3));
    if (open.length) open.forEach((q, i) => g[i ? "lineTo" : "moveTo"](q[0], q[1]));
    g.closePath(); g.fillStyle = hairCol; g.fill("evenodd");
    if (open.length) p.stroke([...open, open[0]], 3.4 * u);
    else p.stroke([[-R, R * 0.7], [0, R * 0.8], [R, R * 0.7]], 3.4 * u);
    p.arc(-hs * R * 0.2, -R * 0.1, R * 0.74, R * 0.74, 210, 262, 4 * u, "rgba(255,255,255,0.22)");
    g.restore();
    p.inkRing(hp, ow * 1.05, thick);
    if (hr === "spiky") fill([[-R * 1.0, -R * 0.5], [-R * 1.2, -R * 1.0], [-R * 0.7, -R * 0.92], [-R * 0.62, -R * 1.42], [-R * 0.2, -R * 1.08], [R * 0.12, -R * 1.5], [R * 0.36, -R * 1.06], [R * 0.84, -R * 1.3], [R * 0.78, -R * 0.82], [R * 1.18, -R * 0.72], [R * 0.94, -R * 0.46], [0, -R * 0.82]], hairCol, ow * 0.8);
  }
  if (!hback && !o.wraps) {
    const u2 = u, fx = hs * R * 0.9, k = Math.max(0.5, hc), fy = (look.headPitch ?? 0) * R * 0.4;
    if (o.beard) felt([[fx - R * 0.7 * k, R * 0.26 + fy], [fx - R * 0.34 * k, R * 0.6 + fy], [fx, R * 0.66 + fy], [fx + R * 0.34 * k, R * 0.6 + fy], [fx + R * 0.7 * k, R * 0.26 + fy], [fx + R * 0.54 * k, R * 1.02], [fx + R * 0.28 * k, R * 1.24], [fx + R * 0.12 * k, R * 1.14], [fx, R * 1.38], [fx - R * 0.14 * k, R * 1.16], [fx - R * 0.3 * k, R * 1.26], [fx - R * 0.54 * k, R * 1.02]], o.beard, R * 0.8, ow * 0.85);
    if (o.moustache) felt([[fx, R * 0.2 + fy], [fx + R * 0.22 * k, R * 0.15 + fy], [fx + R * 0.46 * k, R * 0.29 + fy], [fx + R * 0.2 * k, R * 0.29 + fy], [fx, R * 0.25 + fy], [fx - R * 0.2 * k, R * 0.29 + fy], [fx - R * 0.46 * k, R * 0.29 + fy], [fx - R * 0.22 * k, R * 0.15 + fy]], o.moustache, R * 0.5, ow * 0.45);
    const lens = (side: number) => { const a = hy + side * 0.3; return Math.cos(a) < 0.15 ? null : { x: R * Math.sin(a) * 0.94, k: Math.max(0.45, Math.cos(a) / Math.cos(0.3)) }; };
    if (o.glasses || o.shades) {
      for (const side of [-1, 1]) {
        const L = lens(side);
        if (!L) continue;
        if (o.glasses) p.ell(L.x, fy, 12.5 * u2 * L.k, 11.5 * u2, "rgba(200,230,255,0.22)", 3.4 * u2);
        if (o.shades) { p.poly([[L.x - 13 * u2 * L.k, fy - 6 * u2], [L.x + 13 * u2 * L.k, fy - 6 * u2], [L.x + 10 * u2 * L.k, fy + 7 * u2], [L.x - 10 * u2 * L.k, fy + 7 * u2]], "#2a2435", 3 * u2); p.stroke([[L.x - 6 * u2 * L.k, fy - 2 * u2], [L.x - 2 * u2 * L.k, fy + 2 * u2]], 2 * u2, "#ffffff"); }
      }
      const a = lens(-1), b = lens(1);
      if (a && b) p.stroke([[a.x + 11 * u2 * a.k, fy - 3 * u2], [b.x - 11 * u2 * b.k, fy - 3 * u2]], 3.4 * u2);
    }
  }
  drawHat(p, o, R, hatCol, hs, hc, t);
  drawFaceFx(p, R, look.face, t);
  g.restore();

  ([0, 1] as const).forEach((i) => { if (inFront[i]) arm(i); });
  if (look.bones) drawBones(p, sk, P);
};

// The skeleton on top of the drawing, for checking poses.
const drawBones = (p: Pen, sk: Skeleton, P: (q: V) => V) => {
  const chains: V[][] = [[sk.head, sk.neck, sk.chest, sk.pelvis], ...[0, 1].map((i) => [sk.chest, sk.shoulders[i], sk.elbows[i], sk.hands[i]]), ...[0, 1].map((i) => [sk.pelvis, sk.hips[i], sk.knees[i], sk.feet[i]])];
  for (const chain of chains) p.stroke(chain.map((q) => [P(q)[0], P(q)[1]] as P2), 5, "#35d0ff");
  for (const q of chains.flat()) p.dot(P(q)[0], P(q)[1], 7, "#ffd23f");
};

// Hats sit on the head; `hs`/`hc` (sine and cosine of the head turn) slide peaks and badges round it.
const drawHat = (p: Pen, o: Wear, R: number, col: string, hs: number, hc: number, t: number) => {
  const u = R / 50, ow = 4.4 * u, light = rad(-120), back = hc < -0.2, x = hs * R * 0.16;
  const trim = hex(o.trim ?? "#e8b830");
  const fill = (pts: P2[], c: string, w = ow) => { p.shadedFill(pts, hex(c), darker(c), light, R, 0.35); p.poly(pts, null, w); p.arc(x - R * 0.1, -R * 0.95, R * 0.52, R * 0.36, 205, 255, 3 * u, "rgba(255,255,255,0.18)"); };
  const solidFill = (pts: P2[], c: string, w = ow) => { p.shadedFill(pts, hex(c), darker(c), light, R, 0.35); p.poly(pts, null, w); };
  const dome = (top: number, y: number, wide: number, c = col) => solidFill([...curve([x - R * wide, R * y], [x - R * wide * 0.8, R * (y + top) * 0.56], [x, R * top * 0.86], 10), ...curve([x, R * top * 0.86], [x + R * wide * 0.8, R * (y + top) * 0.56], [x + R * wide, R * y], 10), ...curve([x + R * wide, R * y], [x, R * (y - 0.15)], [x - R * wide, R * y], 8)] as P2[], c);
  const brim = (y: number, a: number, b: number, c = col, cx = x) => solidFill(ellPts(cx, R * y, R * a, R * b) as P2[], c);
  const peak = (y: number, c = col) => {
    if (back) return;
    if (Math.abs(hs) > 0.6) solidFill([[x + hs * R * 0.6, R * y - R * 0.06], [x + hs * R * 1.5, R * y + R * 0.05], [x + hs * R * 0.7, R * y + R * 0.12]], c);
    else brim(y + 0.02, 0.66, 0.11, c, x + hs * R * 0.35);
  };
  const front = (fn: (cx: number) => void) => { if (!back) fn(x + hs * R * 0.5); };
  switch (o.hat) {
    case "hijab": {
      const g = p.g;
      g.save(); g.beginPath();
      const outer = ellPts(0, 0, R * 1.15, R * 1.12) as P2[];
      outer.forEach((q, i) => g[i ? "lineTo" : "moveTo"](q[0], q[1])); g.closePath();
      if (!back) { const inner = ellPts(hs * R * 0.5, R * 0.1, R * (0.86 - 0.2 * Math.abs(hs)), R * 0.86) as P2[]; [...inner].reverse().forEach((q, i) => g[i ? "lineTo" : "moveTo"](q[0], q[1])); g.closePath(); }
      g.fillStyle = col; g.fill("evenodd"); g.restore();
      p.inkRing(outer, ow, thickAngle(light));
      if (!back) p.ell(hs * R * 0.5, R * 0.1, R * (0.86 - 0.2 * Math.abs(hs)), R * 0.86, null, 3.4 * u);
      solidFill([[-R * 0.86, R * 0.82], [hs * R * 0.4, R * 1.04], [R * 0.86, R * 0.82], [R * 0.6, R * 1.34], [hs * R * 0.3, R * 1.72], [-R * 0.6, R * 1.34]], col);
      break;
    }
    case "hood": p.arc(hs * R * 0.2, -R * 0.02, R * 1.06, R * 1.04, 165, 375, 9 * u); p.arc(hs * R * 0.2, -R * 0.02, R * 1.06, R * 1.04, 168, 372, 5 * u, col); break;
    case "cap": dome(-1.55, -0.5, 1.0); peak(-0.52, mul(col, SH_CLOTH)); p.dot(x, -R * 1.3, 4 * u, trim); break;
    case "hardhat": dome(-1.72, -0.52, 1.0); brim(-0.52, 1.24, 0.12); p.stroke([[x, -R * 1.42], [x, -R * 0.7]], 6 * u, "rgba(255,255,255,0.35)"); break;
    case "firefighter": dome(-1.85, -0.5, 1.04); brim(-0.5, 1.3, 0.14); front((cx) => { solidFill([[cx - R * 0.26, -R * 1.34], [cx + R * 0.26, -R * 1.34], [cx + R * 0.2, -R * 0.84], [cx, -R * 0.72], [cx - R * 0.2, -R * 0.84]], "#f4f2ee"); p.ell(cx, -R * 1.04, 5 * u, 7 * u, "#f08a2c", 2 * u); }); break;
    case "straw": brim(-0.62, 1.55, 0.25, "#e8c468"); dome(-1.62, -0.64, 0.82, "#e8c468"); p.band([[x - R * 0.78, -R * 0.76], [x, -R * 0.86], [x + R * 0.78, -R * 0.76]], trim, 6 * u, 1.8 * u); break;
    case "peci": solidFill([[x - R * 0.82, -R * 0.52], [x - R * 0.66, -R * 1.34], [x, -R * 1.22], [x + R * 0.66, -R * 1.34], [x + R * 0.82, -R * 0.52], [x, -R * 0.68]], col); break;
    case "crown": solidFill([[x - R * 0.82, -R * 0.56], [x - R * 0.96, -R * 1.52], [x - R * 0.46, -R * 1.1], [x - R * 0.24, -R * 1.66], [x, -R * 1.16], [x + R * 0.24, -R * 1.66], [x + R * 0.46, -R * 1.1], [x + R * 0.96, -R * 1.52], [x + R * 0.82, -R * 0.56], [x, -R * 0.76]], "#f2bf2f"); for (const k of [-0.96, -0.24, 0.24, 0.96]) { p.dot(x + R * k, -R * (Math.abs(k) > 0.5 ? 1.54 : 1.68), 5 * u); p.dot(x + R * k, -R * (Math.abs(k) > 0.5 ? 1.54 : 1.68), 3.4 * u, "#f8f6f0"); } if (!back) for (const [k, cl] of [[-0.45, "#3b7fd6"], [0, "#e0353f"], [0.45, "#38b26a"]] as const) p.ell(x + R * k + hs * R * 0.2, -R * 0.86, R * 0.1, R * 0.1, cl, 2 * u); break;
    case "chef": for (const [dx, dy, r] of [[-0.55, -1.38, 0.44], [0.55, -1.38, 0.44], [0, -1.62, 0.54]]) solidFill(ellPts(x + R * dx, R * dy, R * r, R * r) as P2[], "#ffffff"); solidFill([[x - R * 0.74, -R * 0.56], [x - R * 0.74, -R * 1.24], [x + R * 0.74, -R * 1.24], [x + R * 0.74, -R * 0.56], [x, -R * 0.72]], "#ffffff"); break;
    case "nurse": solidFill([[x - R * 0.7, -R * 0.68], [x - R * 0.58, -R * 1.3], [x + R * 0.58, -R * 1.3], [x + R * 0.7, -R * 0.68], [x, -R * 0.84]], "#ffffff"); front((cx) => { p.stroke([[cx, -R * 1.18], [cx, -R * 0.92]], 5 * u, "#e0353f"); p.stroke([[cx - R * 0.13, -R * 1.05], [cx + R * 0.13, -R * 1.05]], 5 * u, "#e0353f"); }); break;
    case "police": solidFill([[x - R * 1.04, -R * 1.28], [x, -R * 1.56], [x + R * 1.04, -R * 1.28], [x + R * 0.82, -R * 0.66], [x - R * 0.82, -R * 0.66]], col); peak(-0.62, "#22202a"); front((cx) => p.ell(cx, -R * 1.02, R * 0.16, R * 0.18, "#f2c230", 2.4 * u)); break;
    case "pilot": dome(-1.5, -0.66, 0.94, "#f4f2ee"); p.band([[x - R * 0.9, -R * 0.72], [x, -R * 0.86], [x + R * 0.9, -R * 0.72]], col, 9 * u, 2 * u); peak(-0.62, "#22202a"); front((cx) => { for (const k of [-1, 1]) p.poly([[cx, -R * 1.02], [cx + k * R * 0.5, -R * 1.14], [cx + k * R * 0.34, -R * 0.94]], "#f2c230", 2 * u); p.ell(cx, -R * 1.04, R * 0.11, R * 0.11, "#f2c230", 2 * u); }); break;
    case "cowboy": dome(-1.95, -0.66, 0.74); solidFill([...curve([x - R * 1.6, -R * 0.96], [x, -R * 0.26], [x + R * 1.6, -R * 0.96], 14), ...curve([x + R * 1.6, -R * 0.96], [x, -R * 0.68], [x - R * 1.6, -R * 0.96], 14)] as P2[], col); p.band([[x - R * 0.68, -R * 0.84], [x, -R * 0.92], [x + R * 0.68, -R * 0.84]], trim, 6 * u, 1.8 * u); break;
    case "fedora": brim(-0.66, 1.3, 0.18); dome(-1.66, -0.68, 0.8); p.band([[x - R * 0.76, -R * 0.82], [x, -R * 0.92], [x + R * 0.76, -R * 0.82]], trim, 7 * u, 1.8 * u); p.stroke([[x, -R * 1.42], [x, -R * 1.16]], 3 * u); break;
    case "tophat": brim(-0.64, 1.18, 0.16); solidFill([[x - R * 0.66, -R * 0.68], [x - R * 0.74, -R * 1.86], [x + R * 0.74, -R * 1.86], [x + R * 0.66, -R * 0.68]], col); p.band([[x - R * 0.68, -R * 0.86], [x + R * 0.68, -R * 0.86]], trim, 7 * u, 1.8 * u); break;
    case "pirate": solidFill([...curve([x - R * 1.45, -R * 0.66], [x, -R * 2.1], [x + R * 1.45, -R * 0.66], 16), ...curve([x + R * 1.45, -R * 0.66], [x, -R * 0.96], [x - R * 1.45, -R * 0.66], 10)] as P2[], col); front((cx) => { p.ell(cx, -R * 1.2, R * 0.18, R * 0.17, "#ffffff", 2 * u); p.dot(cx - R * 0.07, -R * 1.22, 2.4 * u); p.dot(cx + R * 0.07, -R * 1.22, 2.4 * u); }); break;
    case "wizard": brim(-0.66, 1.34, 0.18); solidFill([[x - R * 0.82, -R * 0.7], [x - R * 0.18, -R * 1.9], [x + R * 0.7 + Math.sin(t * 0.2) * 4 * u, -R * 2.18], [x + R * 0.36, -R * 1.7], [x + R * 0.82, -R * 0.7], [x, -R * 0.82]], col); p.band([[x - R * 0.74, -R * 0.86], [x, -R * 0.98], [x + R * 0.74, -R * 0.86]], trim, 7 * u, 1.8 * u); break;
    case "jester": for (const [k, c] of [[-1, "#e0353f"], [1, "#38b26a"], [0, "#3b7fd6"]] as const) { const sway = Math.sin(t * 0.4 + k) * 5 * u, tip: P2 = [x + k * R * 1.5 + sway, k ? -R * 0.9 : -R * 2.05]; solidFill([[x + k * R * 0.2 - R * 0.4, -R * 0.74], [x + k * R * 0.8, -R * 1.45], tip, [x + k * R * 0.9, -R * 1.02], [x + k * R * 0.2 + R * 0.4, -R * 0.74]], c); p.ell(tip[0], tip[1], 5 * u, 5 * u, "#f2c230", 2 * u); } p.band([[x - R * 0.9, -R * 0.66], [x, -R * 0.8], [x + R * 0.9, -R * 0.66]], "#f2c230", 8 * u, 2 * u); break;
    case "cone": solidFill([[x - R * 0.7, -R * 0.72], [x + R * 0.2, -R * 2.2], [x + R * 0.62, -R * 0.74], [x, -R * 0.86]], col); p.band([[x - R * 0.72, -R * 0.76], [x, -R * 0.9], [x + R * 0.64, -R * 0.78]], trim, 7 * u, 1.8 * u); p.stroke(curve([x + R * 0.2, -R * 2.2], [x + R * 1.2, -R * 1.7 + Math.sin(t * 0.25) * 8 * u], [x + R * 1.3, -R * 0.7]) as P2[], 5 * u, "#ffd7e6"); break;
    case "turban": dome(-1.98, -0.46, 1.1); p.stroke([[x - R * 1.0, -R * 0.82], [x, -R * 1.02], [x + R * 0.9, -R * 1.2]], 3 * u); p.stroke([[x - R * 0.86, -R * 1.16], [x, -R * 1.02], [x + R * 1.0, -R * 0.74]], 3 * u); front((cx) => p.ell(cx, -R * 1.02, R * 0.15, R * 0.18, "#e0353f", 2.4 * u)); break;
    case "pharaoh": for (const k of [-1, 1]) { solidFill([[x + k * R * 0.5, -R * 0.92], [x + k * R * 1.32, -R * 0.2], [x + k * R * 1.28, R * 1.05], [x + k * R * 0.86, R * 1.05], [x + k * R * 0.9, -R * 0.3]], "#f2bf2f"); for (const y of [0.1, 0.45, 0.8]) p.stroke([[x + k * R * 0.94, R * y], [x + k * R * 1.24, R * y]], 5 * u, "#2a62a8"); } dome(-1.6, -0.5, 1.04, "#f2bf2f"); for (const k of [-0.5, 0, 0.5]) p.stroke([[x + R * k * 0.8, -R * 1.26], [x + R * k, -R * 0.66]], 5 * u, "#2a62a8"); break;
    case "viking": for (const k of [-1, 1]) solidFill([...curve([x + k * R * 0.78, -R * 0.9], [x + k * R * 1.55, -R * 1.0], [x + k * R * 1.5, -R * 1.72], 10), ...curve([x + k * R * 1.5, -R * 1.72], [x + k * R * 1.18, -R * 1.22], [x + k * R * 0.66, -R * 1.18], 10)] as P2[], "#f4ead2"); dome(-1.62, -0.5, 1.0, "#aeb8c2"); p.band([[x - R, -R * 0.58], [x, -R * 0.72], [x + R, -R * 0.58]], trim, 6 * u, 1.8 * u); break;
    case "knight": dome(-1.66, -0.46, 1.08, "#c3ccd6"); for (const k of [-1, 1]) solidFill([[k * R * 1.08, -R * 0.5], [k * R * 0.76, -R * 0.54], [k * R * 0.72, R * 0.62], [k * R * 1.02, R * 0.5]], "#c3ccd6"); front((cx) => p.stroke([[cx, -R * 0.7], [cx, -R * 0.1]], 6 * u, "#8d99a6")); solidFill(ellPts(x - hs * R * 0.3, -R * 1.5, R * 0.42, R * 0.22) as P2[], o.trim ?? "#c4303a"); break;
    case "samurai": dome(-1.7, -0.44, 1.14); for (const k of [-1, 1]) solidFill([[k * R * 0.96, -R * 0.56], [k * R * 1.5, R * 0.14], [k * R * 1.3, R * 0.5], [k * R * 0.94, -R * 0.1]], col); front((cx) => { solidFill([...curve([cx - R * 0.72, -R * 1.9], [cx - R * 0.55, -R * 1.02], [cx, -R * 1.04], 10), ...curve([cx, -R * 1.04], [cx + R * 0.55, -R * 1.02], [cx + R * 0.72, -R * 1.9], 10), ...curve([cx + R * 0.72, -R * 1.9], [cx, -R * 0.9], [cx - R * 0.72, -R * 1.9], 12)] as P2[], "#f2c230", 3 * u); }); break;
    case "roman": solidFill(ellPts(x, -R * 1.04, R * 1.18, R * 0.96, 180, 360) as P2[], o.trim ?? "#c4303a"); for (const k of [-0.7, -0.35, 0, 0.35, 0.7]) p.stroke([[x + R * k * 0.62, -R * 1.5 + Math.abs(k) * R * 0.14], [x + R * k * 0.96, -R * 1.88 + Math.abs(k) * R * 0.3]], 2.4 * u); dome(-1.58, -0.48, 1.04, "#c3ccd6"); p.band([[x - R, -R * 0.56], [x, -R * 0.72], [x + R, -R * 0.56]], "#f2c230", 5 * u, 1.8 * u); for (const k of [-1, 1]) solidFill([[k * R * 1.06, -R * 0.52], [k * R * 0.8, -R * 0.56], [k * R * 0.78, R * 0.28], [k * R * 1.0, R * 0.18]], "#c3ccd6"); break;
    case "bearskin": solidFill([[x - R * 0.9, -R * 0.52], ...(ellPts(x, -R * 1.8, R * 0.98, R * 0.72, 180, 360) as P2[]), [x + R * 0.9, -R * 0.52], [x, -R * 0.68]], "#2a2630"); for (let i = 0; i < 14; i++) { const a = i * 2.4, rx = Math.cos(a) * R * 0.55 * (i / 14 + 0.4), ry = -R * 1.5 + Math.sin(a) * R * 0.7 * (i / 14 + 0.3); p.stroke([[x + rx, ry], [x + rx + 3 * u, ry + 8 * u]], 2 * u); } front((cx) => p.arc(cx, -R * 0.2, R * 0.86, R * 1.0, 20, 160, 3 * u, "#f2c230")); break;
    case "sailor": brim(-0.78, 1.0, 0.2, "#f4f2ee"); dome(-1.45, -0.82, 0.74, "#f4f2ee"); p.band([[x - R * 0.7, -R * 0.9], [x, -R * 1.0], [x + R * 0.7, -R * 0.9]], "#27466e", 6 * u, 1.8 * u); break;
    case "beanie": dome(-1.76, -0.46, 1.02); p.band([[x - R * 0.98, -R * 0.56], [x, -R * 0.74], [x + R * 0.98, -R * 0.56]], trim, 10 * u, 2 * u); solidFill(ellPts(x + Math.sin(t * 0.3) * 3 * u, -R * 1.56, R * 0.2, R * 0.2) as P2[], trim); break;
    case "bandana": dome(-1.55, -0.46, 1.03); for (const [dx, dy] of [[-0.5, -0.82], [0.05, -1.05], [0.52, -0.8]]) p.dot(x + R * dx, R * dy, 4 * u, "#ffffff"); solidFill([[-hs * R + R * 0.9, -R * 0.62], [-hs * R + R * 1.4, -R * 0.5 + Math.sin(t * 0.4) * 4 * u], [-hs * R + R * 1.25, -R * 0.24]], col); break;
    case "judge": dome(-1.34, -0.42, 1.06, "#eeecf0"); for (const k of [-0.6, -0.2, 0.2, 0.6]) p.arc(x + R * k, -R * 0.8, R * 0.2, R * 0.14, 190, 350, 2.4 * u); break;
    case "astronaut": p.ell(0, 0, R * 1.42, R * 1.4, "rgba(160,215,255,0.16)", ow * 1.3); p.arc(-R * 0.1, -R * 0.1, R * 1.14, R * 1.12, 190, 250, 7 * u, "rgba(255,255,255,0.7)"); solidFill([[-R * 1.16, R * 1.0], [R * 1.16, R * 1.0], [R * 0.9, R * 1.36], [-R * 0.9, R * 1.36]], "#d7dde6"); break;
    case "flower": for (const [dx, dy, c] of [[-0.86, -0.62, "#ff8fb0"], [-0.52, -0.92, "#f8f6f0"]] as const) { for (let i = 0; i < 5; i++) p.ell(x + R * dx + Math.cos(i * 1.257) * 8 * u, R * dy + Math.sin(i * 1.257) * 8 * u, 6 * u, 6 * u, c, 2 * u); p.dot(x + R * dx, R * dy, 4.6 * u, "#f2c230"); } break;
  }
};
