import { useSyncExternalStore } from "react";

type Note = { hertz: number; at: number; seconds: number };

/** Two rising notes. */
const PASS: Note[] = [
  { hertz: 659, at: 0, seconds: 0.18 },
  { hertz: 988, at: 0.12, seconds: 0.4 },
];
/** A longer fanfare, clearly different from PASS. */
const LEVEL_UP: Note[] = [
  { hertz: 523, at: 0, seconds: 0.16 },
  { hertz: 659, at: 0.13, seconds: 0.16 },
  { hertz: 784, at: 0.26, seconds: 0.16 },
  { hertz: 1047, at: 0.39, seconds: 0.7 },
  { hertz: 1319, at: 0.39, seconds: 0.7 },
];
const VOLUME = 0.12;

let context: AudioContext | null = null;

/** Call from a click: browsers only allow sound after one. */
export function prepareSounds(): void {
  if (typeof AudioContext === "undefined") return;
  context ??= new AudioContext();
  if (context.state !== "running") void context.resume().catch(() => {});
}

export const playPass = (delay = 0) => play(PASS, "sine", delay);
export const playLevelUp = (delay = 0) => play(LEVEL_UP, "triangle", delay);

function play(notes: Note[], type: OscillatorType, delay: number): void {
  if (isMuted() || !context || context.state !== "running") return;
  for (const { hertz, at, seconds } of notes) {
    const start = context.currentTime + delay + at;
    const gain = context.createGain();
    gain.gain.setValueAtTime(0, start);
    gain.gain.linearRampToValueAtTime(VOLUME, start + 0.01);
    gain.gain.exponentialRampToValueAtTime(0.0001, start + seconds);
    gain.connect(context.destination);
    const tone = context.createOscillator();
    tone.type = type;
    tone.frequency.value = hertz;
    tone.connect(gain);
    tone.start(start);
    tone.stop(start + seconds);
  }
}

const MUTED_KEY = "practice-muted";
const listeners = new Set<() => void>();
let mutedHere: boolean | null = null; // used when storage is blocked

function isMuted(): boolean {
  try {
    return localStorage.getItem(MUTED_KEY) === "1";
  } catch {
    return mutedHere ?? false;
  }
}

function setMuted(muted: boolean): void {
  mutedHere = muted;
  try {
    localStorage.setItem(MUTED_KEY, muted ? "1" : "0");
  } catch {
    // Private browsing: the choice lasts until the page is closed.
  }
  listeners.forEach((listener) => listener());
}

const subscribe = (listener: () => void) => {
  listeners.add(listener);
  window.addEventListener("storage", listener); // another tab
  return () => {
    listeners.delete(listener);
    window.removeEventListener("storage", listener);
  };
};

export function useMuted(): [boolean, (muted: boolean) => void] {
  return [useSyncExternalStore(subscribe, isMuted, () => false), setMuted];
}
