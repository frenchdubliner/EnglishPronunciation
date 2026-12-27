import type { Phoneme, SoundProgress } from "@/contracts";
import { bandOf, type Band } from "@/lib/score";

/** Scores vary between recordings, so a smaller difference means nothing. */
const MIN_CHANGE = 5;

export interface SoundTile {
  symbol: string;
  example: string | null;
  sound: SoundProgress;
  /** Points gained or lost since the recordings before; null if small or unknown. */
  change: number | null;
}

export interface SoundGroups {
  practised: Record<Band, SoundTile[]>;
  untried: Phoneme[];
}

export function groupSounds(phonemes: Phoneme[], sounds: SoundProgress[]): SoundGroups {
  const examples = new Map(phonemes.map((p) => [p.symbol, p.example_word]));
  const practised: SoundGroups["practised"] = { poor: [], close: [], good: [] };
  for (const sound of sounds) {
    const { phoneme: symbol, recent_score, previous_score } = sound;
    const change = previous_score === null ? 0 : Math.round(recent_score - previous_score);
    practised[bandOf(recent_score)].push({
      symbol,
      example: examples.get(symbol) ?? null,
      sound,
      change: Math.abs(change) >= MIN_CHANGE ? change : null,
    });
  }
  const tried = new Set(sounds.map((s) => s.phoneme));
  return { practised, untried: phonemes.filter((p) => !tried.has(p.symbol)) };
}
