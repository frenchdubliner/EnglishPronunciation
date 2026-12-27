import type { AudioClip, Exercise, PhonemeScore } from "@/contracts";

interface Span {
  start_ms: number;
  end_ms: number;
}

// The timings mark where a sound is clearest, so words begin a little earlier and end later.
const BEFORE_MS = 80;
const AFTER_MS = 200;
/** Words run into each other. Less cuts final consonants; more lets the next word be heard. */
const OVERLAP_MS = 50;

/** One word with some margin, but hardly any of its neighbours. Single sounds are too short to hear. */
function wordClip(source: string | Blob, words: (Span | null)[], index: number): AudioClip | null {
  const word = words[index];
  if (!word) return null;
  const previousEnd = words[index - 1]?.end_ms ?? 0;
  const nextStart = words[index + 1]?.start_ms ?? Infinity;
  return {
    source,
    startMs: Math.max(0, word.start_ms - BEFORE_MS, previousEnd - OVERLAP_MS),
    endMs: Math.min(word.end_ms + AFTER_MS, nextStart + OVERLAP_MS),
  };
}

export const correctWord = (exercise: Exercise, url: string, index: number) =>
  wordClip(
    url,
    exercise.words.map((word) => word.reference_span ?? null),
    index,
  );

export function learnerWord(
  exercise: Exercise,
  scores: PhonemeScore[],
  recording: Blob,
  index: number,
): AudioClip | null {
  const spans = exercise.words.map((_, i) => {
    const sounds = scores.filter((score) => score.word_index === i);
    if (sounds.length === 0) return null;
    return {
      start_ms: Math.min(...sounds.map((s) => s.start_ms)),
      end_ms: Math.max(...sounds.map((s) => s.end_ms)),
    };
  });
  return wordClip(recording, spans, index);
}
