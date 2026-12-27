import type { Band } from "./score";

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
