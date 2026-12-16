// Body acting. An expression or a gesture moves the whole body, not only the face: hops, shakes,
// slumps, flailing arms, stamping feet. Everything is a pure function of the frame.
import type { V } from "./skeleton";

export type Motion = {
  lift: number; dx: number; // world units
  squash: number; // + squash, - stretch
  lean: number; tilt: number; crouch: number; headX: number; headY: number; headZ: number; // radians
  hands: [V, V]; // added to each hand, design units [screen left, screen right]
  feet: [number, number]; // how high each foot is off the floor, design units
};
export const still = (): Motion => ({ lift: 0, dx: 0, squash: 0, lean: 0, tilt: 0, crouch: 0, headX: 0, headY: 0, headZ: 0, hands: [[0, 0, 0], [0, 0, 0]], feet: [0, 0] });

const { sin, cos, abs, max, PI, exp } = Math;
const bump = (d: number, len: number) => (d >= 0 && d < len ? sin((PI * d) / len) : 0);
const push = (m: Motion, i: 0 | 1, x: number, y: number, z = 0) => { m.hands[i] = [m.hands[i][0] + x, m.hands[i][1] + y, m.hands[i][2] + z]; };
const both = (m: Motion, fn: (i: 0 | 1, s: -1 | 1) => void) => { fn(0, -1); fn(1, 1); };

/** `age` = frames since the expression started, `t` = frame plus a per-character offset. */
export const emotion = (m: Motion, name: string, age: number, t: number) => {
  const ease = Math.min(1, age / 8);
  const calm = 0.35 + 0.65 * exp(-max(0, age - 20) / 30); // big first reaction, then settles
  switch (name) {
    case "shocked": {
      m.lift += bump(age, 11) * 0.24;
      m.squash += bump(age + 3, 4) * 0.12 - bump(age, 9) * 0.14 + bump(age - 11, 7) * 0.1;
      m.lean -= 0.14 * exp(-age / 30); m.headX -= 0.28 * exp(-age / 18);
      both(m, (i, s) => { const k = bump(age, 26) + 0.35 * ease; push(m, i, s * 70 * k, 90 * k); });
      m.feet = [bump(age, 11) * 50, bump(age, 11) * 30];
      if (age > 12) m.dx += sin(t * 2.8) * 0.006 * calm;
      break;
    }
    case "panic": {
      m.dx += sin(t * 1.9) * 0.07 * ease; m.lift += abs(sin(t * 0.8)) * 0.1; m.tilt += sin(t * 0.9) * 0.1;
      m.headZ += sin(t * 1.3) * 0.16;
      both(m, (i, s) => push(m, i, s * (60 + sin(t * 1.5 + i * PI) * 40) * ease, (90 + sin(t * 1.2 + i * 2.2) * 80) * ease));
      m.feet = [max(0, sin(t * 1.4)) * 40, max(0, -sin(t * 1.4)) * 40];
      break;
    }
    case "scared": {
      m.dx += sin(t * 3.1) * 0.016; m.lean -= 0.14 * ease; m.crouch += 0.08 * ease; m.headZ += sin(t * 2.7) * 0.03;
      both(m, (i, s) => push(m, i, -s * 14 * ease + sin(t * 3 + i) * 5, 55 * ease, 40 * ease));
      break;
    }
    case "happy":
    case "starstruck": {
      const w = name === "happy" ? PI / 8 : PI / 7, hop = abs(sin(age * w));
      m.lift += hop * 0.14 * calm; m.squash += (max(0, 0.35 - hop) * 0.18 - hop * 0.03) * calm;
      m.headZ += sin(age * w * 0.5) * 0.18 * calm; m.headX -= 0.1 * ease; m.tilt += sin(age * w * 0.5) * 0.07 * calm;
      both(m, (i, s) => push(m, i, s * 30 * calm, (hop * 45 + (name === "starstruck" ? 90 : 0)) * calm));
      break;
    }
    case "angry": {
      m.dx += sin(t * 2.4) * 0.012; m.lean += 0.2 * ease; m.headX += 0.12 * ease; m.headZ += sin(t * 2.2) * 0.04;
      m.squash += bump(age, 8) * 0.08;
      both(m, (i, s) => push(m, i, s * 34 * ease, sin(t * 1.7 + i * PI) * 22 * ease, -20 * ease));
      const stomp = age % 16; // stamps the right foot
      m.feet = [0, stomp < 8 ? sin((PI * stomp) / 8) * 55 * calm : 0];
      m.squash += stomp >= 8 && stomp < 11 ? 0.04 * calm : 0;
      break;
    }
    case "annoyed": m.headY -= 0.38 * ease; m.headX -= 0.08 * ease; m.lean -= 0.05 * ease; m.feet = [abs(sin(t * 0.6)) * 14, 0]; break;
    case "sad": m.lean += 0.15 * ease; m.headX += 0.36 * ease; m.crouch += 0.04 * ease; m.tilt += sin(t * 0.09) * 0.04; m.squash += 0.025 * ease; break;
    case "crying": {
      const sob = abs(sin(t * 0.55));
      m.lean += 0.14 * ease; m.headX += 0.2 * ease; m.squash += sob * 0.05; m.crouch += 0.04 * ease;
      both(m, (i, s) => push(m, i, -s * 66 * ease, (350 + sob * 22) * ease, 120 * ease)); // hands to the eyes
      break;
    }
    case "proud": m.lean -= 0.11 * ease; m.headX -= 0.26 * ease; m.squash -= 0.04 * ease; m.tilt += sin(t * 0.14) * 0.05; break;
    case "smug": m.headZ += 0.18 * ease; m.lean -= 0.07 * ease; m.headX -= 0.08 * ease; m.tilt += sin(t * 0.16) * 0.03; break;
    case "thinking": m.headZ += 0.18 * ease; m.headX -= 0.14 * ease; m.headY += sin(t * 0.08) * 0.2; m.feet = [0, max(0, sin(t * 0.55)) * 12]; break;
    case "confused": m.headZ += (0.26 + sin(age * 0.5) * 0.14 * exp(-age / 14)) * ease; m.headY += sin(t * 0.14) * 0.24; break;
    case "dizzy": m.dx += sin(t * 0.24) * 0.09; m.tilt += cos(t * 0.24) * 0.15; m.headZ += sin(t * 0.24 + 1) * 0.26; m.headX += cos(t * 0.24 + 1) * 0.16; break;
    case "embarrassed": m.tilt += sin(t * 0.3) * 0.08; m.headX += 0.16 * ease; m.headY -= 0.22 * ease; both(m, (i, s) => push(m, i, -s * 40 * ease, 20 * ease, 50 * ease)); break;
    case "sleepy": { const nod = (t % 54) / 54; m.headX += (nod < 0.8 ? nod * 0.45 : (1 - nod) * 1.8) * ease; m.lean += 0.07 * ease; m.headZ += 0.1 * ease; break; }
    case "knockedOut": m.tilt += 0.22 * ease; m.headZ += 0.35 * ease; m.crouch += 0.14 * ease; break;
    case "determined": m.lean += 0.14 * ease; m.crouch += 0.04 * ease; m.headX += 0.06 * ease; m.squash += bump(age, 8) * 0.08; break;
  }
};

/** Movement that keeps a gesture alive after the arms arrive. `w` = how far the gesture is in (0-1). */
export const gesture = (m: Motion, pose: string, age: number, t: number, w: number) => {
  switch (pose) {
    case "wave": push(m, 1, sin(t * 0.95) * 42 * w, -abs(sin(t * 0.95)) * 8 * w); m.headZ -= 0.1 * w; m.tilt += sin(t * 0.47) * 0.03 * w; break;
    case "celebrate":
    case "jump": {
      const c = age % 18, air = c < 13 ? sin((PI * c) / 13) : 0, h = (pose === "jump" ? 0.55 : 0.28) * w;
      m.lift += air * h; m.squash += (c >= 13 ? bump(c - 13, 5) * 0.13 : -air * 0.07) * w;
      m.feet = [air * (pose === "jump" ? 80 : 30) * w, air * (pose === "jump" ? 55 : 60) * w];
      both(m, (i, s) => push(m, i, s * air * 20 * w, air * 34 * w));
      break;
    }
    case "armsUp": both(m, (i, s) => push(m, i, s * sin(t * 1.3 + i) * 20 * w, sin(t * 1.3 + i * PI) * 16 * w)); break;
    case "clap": { const gap = abs(sin(t * 1.05)); both(m, (i, s) => push(m, i, s * gap * 46 * w, gap * 6)); m.lift += (1 - gap) * 0.025 * w; m.headZ += sin(t * 0.52) * 0.09 * w; break; }
    case "explain": both(m, (i, s) => push(m, i, s * sin(t * 0.3 + i * 2) * 26 * w, sin(t * 0.52 + i * PI) * 46 * w)); m.headY += sin(t * 0.21) * 0.22 * w; m.headX += sin(t * 0.52) * 0.07 * w; break;
    case "point": push(m, 1, bump(age, 9) * 38 * w, bump(age, 9) * 10); m.lean += bump(age, 14) * 0.1; m.squash += bump(age, 8) * 0.05; break;
    case "pointUp": push(m, 1, 0, abs(sin(t * 0.5)) * 18 * w); break;
    case "shrug": both(m, (i, s) => push(m, i, s * bump(age, 16) * 20, bump(age, 16) * 46)); m.headZ += 0.14 * w; break;
    case "think": push(m, 1, sin(t * 0.9) * 4 * w, max(0, sin(t * 0.9)) * 9 * w); break;
    case "bow": { const k = bump(age, 36); m.lean += k * 0.85; m.headX += k * 0.3; m.crouch += k * 0.04; break; }
  }
};

/** Speaking: the mouth opens and closes, the head and hands follow the words. */
export const talking = (m: Motion, t: number) => {
  m.headX += sin(t * 0.62) * 0.09; m.headZ += sin(t * 0.33) * 0.07; m.headY += sin(t * 0.19) * 0.14;
  m.squash += sin(t * 0.62) * 0.012;
  push(m, 0, 0, max(0, sin(t * 0.31)) * 50, max(0, sin(t * 0.31)) * 40);
  push(m, 1, 0, max(0, sin(t * 0.31 + 2.4)) * 50, max(0, sin(t * 0.31 + 2.4)) * 40);
};
