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

export const BAND_LABEL: Record<Band, string> = {
  good: "Clear",
  close: "Nearly there",
  poor: "Needs work",
};

/** Colour plus a different underline, so colour is never the only sign. */
export const BAND_STYLE: Record<Band, string> = {
  good: "bg-green-100 text-green-800 decoration-green-600 decoration-solid",
  close: "bg-yellow-200 text-yellow-950 decoration-yellow-700 decoration-dashed",
  poor: "bg-red-100 text-red-700 decoration-red-600 decoration-wavy",
};
