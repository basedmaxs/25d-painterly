// Bridge standalone untuk cast2d (tanpa React/Remotion/Three.js).
// Mereplikasi penuh sistem acting dari Character.tsx (poses, faces, nods, talk, walk, alive, energy, blink)
// dan merender PNG transparan 1064x1540 dengan telapak kaki tepat di SOLE=975 untuk dipasang di Blender.

import { drawPerson, type Wear } from "./cast2d_src/person";
import { solve, type Act } from "./cast2d_src/skeleton";
import { emotion, gesture, still, talking, type Motion } from "./cast2d_src/acting";
import { WARDROBE, type CastName } from "./cast2d_src/wardrobe";
import { FACES } from "./cast2d_src/faces";
import { POSES, type Pose, type PoseName } from "./cast2d_src/poses";
import type { Face } from "./cast2d_src/face";

// Sama persis dengan Card.tsx: W=760, H=1100, PAD=50, RES=1.4, SOLE=975
export const CARD_W = 760;
export const CARD_H = 1100;
export const CARD_PAD = 50;
export const CARD_RES = 1.4;
export const CARD_SOLE = 975;

const GESTURE_FRAMES = 7;
const FACE_LEAD = 2;
const HEAD_TRAIL = 2;

const clamp01 = (t: number) => Math.max(0, Math.min(1, t));
const easeOut = (t: number) => 1 - Math.pow(1 - clamp01(t), 3);
const easeBack = (t: number) => {
  const c1 = 1.70158;
  const c3 = c1 + 1;
  const x = clamp01(t);
  return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2);
};
const bump = (d: number, len: number) => (d >= 0 && d < len ? Math.sin((Math.PI * d) / len) : 0);

const ARMS: Record<PoseName, [string, string]> = {
  idle: ["hang", "hang"], wave: ["hang", "wave"], point: ["hang", "point"], pointUp: ["hang", "up"],
  shrug: ["shrug", "shrug"], armsUp: ["up", "up"], jump: ["up", "up"], clap: ["clap", "clap"],
  explain: ["explain", "explain"], bow: ["hang", "hang"], think: ["hang", "cheek"], facepalm: ["hang", "face"],
  handsOnHips: ["hip", "hip"], present: ["present", "hang"], cower: ["cover", "cover"], celebrate: ["up", "wave"],
  lookUp: ["hang", "hang"], lookDown: ["hang", "hang"], offer: ["hang", "offer"], water: ["hang", "present"],
  holdUp: ["hang", "cheek"], sit: ["knee", "knee"],
};

const POSE_KEYS = Object.keys(POSES.idle) as (keyof Pose)[];

type PoseKey = { at: number; value: PoseName; dur?: number };
type FaceKey = { word: number; face: string };

export type CharacterSpec = {
  id: string;
  who: CastName | Wear;
  wear?: Partial<Wear>;
  startFace?: string;
  poses?: PoseKey[];
  faces?: FaceKey[];
  nods?: number[];
  talk?: [number, number][];
  alive?: boolean;
  energy?: number;
  seed?: number;
  rageRanges?: [number, number][];
};

export type FrameInput = {
  frame: number;
  relativeYaw: number;
  walking?: boolean;
  walkPhase?: number;
  rageOverride?: boolean;
};

function resolveWear(who: CastName | Wear, extra?: Partial<Wear>): Wear {
  const base = typeof who === "string" ? (WARDROBE[who] as Wear) : who;
  return { ...base, ...(extra || {}) } as Wear;
}

function keyed(frame: number, keys: { at: number; dur?: number; value: number }[], initial: number, easing: (t: number) => number) {
  let prev = initial;
  let cur = initial;
  let t = 1;
  for (const k of [...keys].sort((a, b) => a.at - b.at)) {
    const dur = k.dur ?? GESTURE_FRAMES;
    if (frame < k.at - dur) break;
    prev = cur;
    cur = k.value;
    t = easing(clamp01((frame - k.at + dur) / Math.max(1, dur)));
  }
  return prev + (cur - prev) * t;
}

function poseAt(frame: number, keys: PoseKey[], trail: number, easing: (t: number) => number): Pose {
  const out = {} as Pose;
  for (const p of POSE_KEYS) {
    out[p] = keyed(
      frame - trail,
      keys.map((k) => ({ at: k.at, dur: k.dur, value: (POSES[k.value] || POSES.idle)[p] })),
      POSES.idle[p],
      easing
    );
  }
  return out;
}

function handsAt(frame: number, keys: PoseKey[], easing: (t: number) => number): Act["hands"] {
  let from: PoseName = "idle";
  let to: PoseName = "idle";
  let t = 1;
  for (const k of [...keys].sort((a, b) => a.at - b.at)) {
    const dur = k.dur ?? GESTURE_FRAMES;
    if (frame < k.at - dur) break;
    from = to;
    to = k.value;
    t = easing(clamp01((frame - k.at + dur) / Math.max(1, dur)));
  }
  return [0, 1].map((i) => ({ from: ARMS[from][i], to: ARMS[to][i], t })) as Act["hands"];
}

function faceNow(keys: FaceKey[], start: string | undefined, frame: number) {
  let face = start ?? "neutral";
  let since = 0;
  for (const k of [...keys].sort((x, y) => x.word - y.word)) {
    if (frame >= k.word - FACE_LEAD) {
      face = k.face;
      since = k.word - FACE_LEAD;
    }
  }
  return { name: face, age: Math.max(0, frame - since) };
}

function computeBlink(frame: number, seed: number): number {
  const period = 105 + Math.floor(Math.abs(seed * 17) % 35);
  const ph = (frame + Math.floor(Math.abs(seed * 31))) % period;
  if (ph >= 0 && ph <= 3) return Math.sin((Math.PI * ph) / 3);
  return 0;
}

/** Efek tambahan opsional bergaya komik Pink Prison Cell (dahi gelap + mata merah menyala) */
function drawRageFaceOverlay(g: CanvasRenderingContext2D, headX: number, headY: number, R: number) {
  g.save();
  const grad = g.createLinearGradient(headX, headY - R, headX, headY + R * 0.25);
  grad.addColorStop(0, "rgba(12, 8, 16, 0.90)");
  grad.addColorStop(1, "rgba(12, 8, 16, 0.0)");
  g.fillStyle = grad;
  g.beginPath();
  g.ellipse(headX, headY - R * 0.15, R * 0.92, R * 0.78, 0, Math.PI, Math.PI * 2);
  g.fill();

  g.fillStyle = "#ff1e38";
  g.shadowColor = "#ff0022";
  g.shadowBlur = 14;
  g.beginPath();
  g.ellipse(headX - R * 0.3, headY - R * 0.05, R * 0.13, R * 0.08, 0.22, 0, Math.PI * 2);
  g.fill();
  g.beginPath();
  g.ellipse(headX + R * 0.3, headY - R * 0.05, R * 0.13, R * 0.08, -0.22, 0, Math.PI * 2);
  g.fill();
  g.restore();
}

const canvas = document.createElement("canvas");
canvas.width = Math.round(CARD_W * CARD_RES);
canvas.height = Math.round(CARD_H * CARD_RES);
const ctx = canvas.getContext("2d")!;

(window as any).renderCharacterFrame = (spec: CharacterSpec, input: FrameInput) => {
  const { frame, relativeYaw, walking = false, walkPhase = 0, rageOverride = false } = input;
  const o = resolveWear(spec.who, spec.wear);
  const alive = spec.alive ?? true;
  const energy = spec.energy ?? 1.0;
  const poses = spec.poses ?? [];
  const faces = spec.faces ?? [];
  const nods = spec.nods ?? [];
  const talk = spec.talk ?? [];
  const seed = spec.seed ?? 1.7;
  const ease = alive ? easeBack : easeOut;

  const pose = { ...poseAt(frame, poses, 0, ease) };
  const headPose = { ...poseAt(frame, poses, HEAD_TRAIL, ease) };
  const blink = computeBlink(frame, seed);

  let breathe = 0;
  let lift = 0;
  let squash = 0;

  if (alive) {
    const T = (frame / 30) * Math.PI * 2;
    breathe = Math.sin(T / 2.6 + seed);
    const sway = Math.sin(T / 4.1 + seed * 1.7);
    pose.tilt += sway * 0.035;
    pose.lShoulder += breathe * 0.04;
    pose.rShoulder += breathe * 0.04;
    pose.lElbow += Math.sin(T / 3.3 + seed) * 0.06;
    pose.rElbow += Math.sin(T / 2.9 + seed + 1) * 0.06;
    headPose.headZ += Math.sin(T / 4.1 + seed * 1.7 - 0.6) * 0.05;
    headPose.headY += Math.sin(T / 5.3 + seed) * 0.08;
    headPose.headX += Math.sin(T / 3.7 + seed) * 0.03;

    for (const k of poses) {
      const d = frame - k.at;
      squash += bump(d + 5, 5) * 0.05 - bump(d, 7) * 0.04;
      const dur = k.dur ?? GESTURE_FRAMES;
      const a = bump(frame - (k.at - dur - 2), 4);
      pose.crouch += a * 0.03;
      pose.lShoulder -= a * 0.12;
      pose.rShoulder -= a * 0.12;
      headPose.headX += a * 0.06;
    }
    for (const n of nods) {
      const d = frame - (n - 3);
      headPose.headX += bump(d, 9) * 0.22;
      lift -= bump(d, 9) * 0.025;
    }
  }

  const mood = faceNow(faces, spec.startFace, frame);
  const hands = handsAt(frame, poses, ease);
  const motion: Motion = still();
  const speaking = talk.some(([a, b]) => frame >= a && frame < b);
  const offset = frame + Math.abs(seed * 13);

  if (alive) {
    emotion(motion, mood.name, mood.age, offset);
    let last: PoseKey | undefined;
    for (const k of [...poses].sort((a, b) => a.at - b.at)) {
      if (frame >= k.at - (k.dur ?? GESTURE_FRAMES)) last = k;
    }
    if (last) gesture(motion, last.value, Math.max(0, frame - last.at), offset, hands[1].t);
    if (speaking) talking(motion, offset);

    motion.lift *= energy;
    motion.dx *= energy;
    motion.squash *= energy;
    for (const k of ["lean", "tilt", "crouch", "headX", "headY", "headZ"] as const) motion[k] *= energy;
    motion.hands = motion.hands.map((h) => h.map((v) => v * energy)) as Motion["hands"];
    motion.feet = motion.feet.map((v) => v * energy) as Motion["feet"];

    pose.lean += motion.lean;
    pose.tilt += motion.tilt;
    pose.crouch += motion.crouch;
    headPose.headX += motion.headX;
    headPose.headY += motion.headY;
    headPose.headZ += motion.headZ;
    lift += motion.lift;
    squash += motion.squash;
  }

  const sit = pose.rHip < -1;
  const size = o.size ?? "adult";
  const named = FACES[mood.name] ?? FACES.neutral;
  const resting = mood.name === "neutral" || mood.name === "smile";
  const shown: Face = { ...named, ...(resting ? o.face : {}) };
  if (speaking) {
    shown.mouth = (["O", "grin", "dash", "laugh", "o"] as const)[Math.floor(offset / 3) % 5];
  }

  const act: Act = {
    size,
    sit,
    lean: pose.lean,
    tilt: pose.tilt,
    crouch: sit ? 0 : pose.crouch,
    walking,
    step: walkPhase,
    headX: headPose.headX,
    headZ: headPose.headZ,
    headY: headPose.headY,
    breathe: alive ? Math.sin((frame / 30) * Math.PI * 0.77 + seed) : 0,
    hands,
    handShift: motion.hands,
    footLift: motion.feet,
  };
  const sk = solve(act);

  // Gambar ke canvas transparan (tanpa background)
  ctx.setTransform(1, 0, 0, 1, 0, 0);
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  ctx.setTransform(CARD_RES, 0, 0, CARD_RES, (CARD_PAD + 30) * CARD_RES, CARD_PAD * CARD_RES);

  drawPerson(ctx, o, sk, {
    face: shown,
    blink,
    yaw: relativeYaw,
    headYaw: headPose.headY,
    headPitch: headPose.headX,
    headRoll: headPose.headZ * 0.8,
    t: offset,
  });

  const inRageRange = (spec.rageRanges ?? []).some(([a, b]) => frame >= a && frame <= b);
  if ((rageOverride || inRageRange) && Math.cos(relativeYaw) > -0.2) {
    const headX = 300 + sk.head[0] * Math.cos(relativeYaw) + sk.head[2] * Math.sin(relativeYaw);
    const headY = CARD_SOLE - sk.head[1];
    drawRageFaceOverlay(ctx, headX, headY, size === "kid" ? 110 : 115);
  }

  return {
    dataUrl: canvas.toDataURL("image/png"),
    motion: {
      lift: Math.max(0, lift),
      dx: motion.dx,
      squash,
    },
  };
};
