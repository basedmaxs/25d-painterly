// The engine's 20 expressions, built from the eyes, mouths and brows of toon.ts.
import type { Face } from "./face";

export const FACES: Record<string, Face> = {
  neutral: { eyes: "lid", mouth: "dash" },
  happy: { eyes: "happy", mouth: "laugh", brows: "up", extras: ["blush"] },
  smile: { eyes: "dot", mouth: "smile" },
  smug: { eyes: "lid", mouth: "smirk", brows: "one" },
  shocked: { eyes: "shock", mouth: "O", brows: "up", extras: ["lines"] },
  panic: { eyes: "squeeze", mouth: "laugh", brows: "worried", extras: ["sweat", "lines"] },
  scared: { eyes: "shock", mouth: "teeth", brows: "worried", extras: ["sweat"] },
  confused: { eyes: "dot", mouth: "wave", brows: "one", extras: ["question"] },
  thinking: { eyes: "lid", mouth: "o", brows: "one" },
  dizzy: { eyes: "spiral", mouth: "wave", brows: "none" },
  starstruck: { eyes: "star", mouth: "grin", brows: "up", extras: ["sparkle"] },
  sad: { eyes: "shiny", mouth: "frown", brows: "worried" },
  crying: { eyes: "squeeze", mouth: "frown", brows: "worried", extras: ["tear"] },
  angry: { eyes: "lid", mouth: "teeth", brows: "down", extras: ["vein"] },
  annoyed: { eyes: "slit", mouth: "dash", brows: "down" },
  proud: { eyes: "happy", mouth: "smileWide", brows: "up", extras: ["sparkle"] },
  embarrassed: { eyes: "happy", mouth: "wave", brows: "worried", extras: ["blush", "sweat"] },
  sleepy: { eyes: "dash", mouth: "o", extras: ["zzz"] },
  knockedOut: { eyes: "x", mouth: "O", brows: "none" },
  determined: { eyes: "dot", mouth: "smirk", brows: "down" },
};
