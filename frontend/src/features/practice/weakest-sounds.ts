import type { PhonemeScore } from "@/contracts";
import { bandOf } from "@/lib/score";

/** The sounds most worth repeating, worst first, each sound once. */
export function weakestSounds(scores: readonly PhonemeScore[], limit: number): PhonemeScore[] {
  const seen = new Set<string>();
  return scores
    .filter((s) => bandOf(s.score) !== "good")
    .sort((a, b) => a.score - b.score)
    .filter((s) => !seen.has(s.expected) && seen.add(s.expected))
    .slice(0, limit);
}
