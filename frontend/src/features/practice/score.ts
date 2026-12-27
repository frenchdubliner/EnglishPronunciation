import type { PhonemeScore } from "@/contracts";

/** The same limits as backend/app/modules/srs/scheduling.py: exactly 70 and 80 are "close". */
const PASS_ABOVE = 80;
const FAIL_BELOW = 70;

export type Band = "good" | "close" | "poor";

export function bandOf(score: number): Band {
  if (score > PASS_ABOVE) return "good";
  return score < FAIL_BELOW ? "poor" : "close";
}

/** One decimal where needed, so 80.4 does not look like the 80 that did not pass. */
export const formatScore = (score: number): string => {
  const rounded = Math.round(score * 10) / 10;
  // 80.04 would round to 80 although it passed.
  if (rounded === PASS_ABOVE && score > PASS_ABOVE) return "80.1";
  if (rounded === FAIL_BELOW && score < FAIL_BELOW) return "69.9";
  return String(rounded);
};

/** The sounds most worth repeating, worst first, each sound once. */
export function weakestSounds(scores: readonly PhonemeScore[], limit: number): PhonemeScore[] {
  const seen = new Set<string>();
  return scores
    .filter((s) => bandOf(s.score) !== "good")
    .sort((a, b) => a.score - b.score)
    .filter((s) => !seen.has(s.expected) && seen.add(s.expected))
    .slice(0, limit);
}
