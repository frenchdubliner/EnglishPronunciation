import type { Accent } from "@/contracts";

export interface Hint {
  example: string;
  /** How to shape the mouth. */
  tip: string;
}

/** Symbols are eSpeak's, as listed in backend/app/modules/grading/phonemes.py. */
const SHARED: Record<string, Hint> = {
  // Consonants
  b: { example: "bad", tip: "Close both lips, then open them with your voice on from the start." },
  d: {
    example: "day",
    tip: "Touch the ridge behind your upper teeth, not the teeth themselves, and release with your voice on.",
  },
  dʒ: {
    example: "job",
    tip: "Start with your tongue on the ridge as for D, then release it slowly into the sound in “vision”. Keep your voice on.",
  },
  f: { example: "fan", tip: "Rest your upper teeth on your lower lip and blow. No voice." },
  h: { example: "hat", tip: "Breathe out gently through an open throat, without scraping." },
  j: {
    example: "yes",
    tip: "Raise the middle of your tongue close to the roof of your mouth, as for EE, and glide quickly into the vowel.",
  },
  k: {
    example: "cat",
    tip: "Press the back of your tongue against the soft palate, then release it with a small puff of air.",
  },
  l: {
    example: "leaf",
    tip: "Put the tip of your tongue on the ridge behind your upper teeth and let your voice flow around the sides.",
  },
  m: { example: "man", tip: "Close your lips and hum through your nose." },
  n: {
    example: "no",
    tip: "Press your tongue tip to the ridge behind your upper teeth and hum through your nose, lips open.",
  },
  "n̩": {
    example: "button",
    tip: "Keep your tongue on the ridge and hum straight away, with no vowel before the N.",
  },
  p: { example: "pen", tip: "Close both lips, then let them go with a puff of air. No voice." },
  r: {
    example: "red",
    tip: "Curl your tongue up without touching the roof of your mouth. Do not tap or roll it.",
  },
  s: {
    example: "see",
    tip: "Hold your tongue just behind the ridge, teeth nearly closed, and send a thin stream of air over it. No voice.",
  },
  t: {
    example: "tea",
    tip: "Touch the ridge behind your upper teeth, not the teeth themselves, then release with a small puff of air.",
  },
  tʃ: {
    example: "chin",
    tip: "Start with your tongue on the ridge as for T, then release it into SH. Push your lips forward a little.",
  },
  v: {
    example: "van",
    tip: "Rest your upper teeth on your lower lip as for F and add your voice. Your lips should not touch each other.",
  },
  w: {
    example: "wet",
    tip: "Round your lips into a small circle, then open them quickly. Your teeth should not touch your lip.",
  },
  x: {
    example: "loch",
    tip: "Raise the back of your tongue towards the soft palate, as for K, but let the air scrape through.",
  },
  z: { example: "zoo", tip: "Make an S and add your voice until you feel your throat buzz." },
  ð: {
    example: "this",
    tip: "Put the tip of your tongue lightly between your teeth and let air flow over it, with your voice on.",
  },
  ŋ: {
    example: "sing",
    tip: "Press the back of your tongue against the soft palate and hum through your nose. Do not finish with a G.",
  },
  ɡ: {
    example: "go",
    tip: "Press the back of your tongue against the soft palate and release it with your voice on.",
  },
  ɹ: {
    example: "red",
    tip: "Pull your tongue back and up without touching the roof of your mouth, and round your lips slightly. Do not tap or roll it.",
  },
  ɾ: {
    example: "city (American)",
    tip: "Tap the ridge behind your upper teeth once, very quickly, with your voice on.",
  },
  ʃ: {
    example: "she",
    tip: "Pull your tongue slightly back from the S position, push your lips forward and blow. No voice.",
  },
  ʒ: { example: "vision", tip: "Make a SH and add your voice until you feel a buzz." },
  ʔ: {
    example: "button (American)",
    tip: "Stop the air in your throat for a moment, as in the middle of “uh-oh”.",
  },
  θ: {
    example: "think",
    tip: "Put the tip of your tongue lightly between your teeth and blow air over it. No voice.",
  },
  // Vowels
  aɪ: {
    example: "time",
    tip: "Open your mouth wide, then glide up towards the short I in “sit”, closing your jaw.",
  },
  aɪə: {
    example: "quiet",
    tip: "Glide from an open mouth up towards “sit”, then relax into a short, weak “uh”.",
  },
  aɪɚ: {
    example: "fire",
    tip: "Glide from an open mouth up towards “sit”, then pull your tongue back into an R.",
  },
  aʊ: {
    example: "now",
    tip: "Open your mouth wide, then glide towards the vowel in “put” while rounding your lips.",
  },
  eɪ: {
    example: "day",
    tip: "Start with the vowel in “bed” and glide up towards “sit”. It must move; do not hold one sound.",
  },
  i: { example: "happy", tip: "Spread your lips and keep it short, like a quick EE." },
  iə: {
    example: "idea",
    tip: "Start near EE with your lips spread, then relax into a weak “uh”.",
  },
  iː: {
    example: "see",
    tip: "Spread your lips and raise the front of your tongue high. Hold it longer than the vowel in “sit”.",
  },
  uː: {
    example: "blue",
    tip: "Round your lips tightly, raise your tongue and hold the sound longer than in “put”.",
  },
  æ: {
    example: "cat",
    tip: "Drop your jaw and keep your tongue low and forward, lips slightly spread.",
  },
  ɔ: { example: "off", tip: "Open your mouth, pull your tongue back and round your lips slightly." },
  ɔɪ: { example: "boy", tip: "Start with rounded lips, then glide up to “sit” as you spread them." },
  ə: {
    example: "about",
    tip: "Relax everything: jaw, tongue and lips. Keep it short and weak, whatever the spelling.",
  },
  əl: {
    example: "little",
    tip: "Move straight to the L, tongue tip on the ridge, with almost no vowel before it.",
  },
  ɐ: { example: "again", tip: "Open your mouth slightly, relax your tongue and keep it short and weak." },
  ɛ: {
    example: "bed",
    tip: "Open your mouth halfway with your tongue forward and your lips relaxed. Keep it short.",
  },
  ɜː: {
    example: "nurse",
    tip: "Keep your tongue in the middle of your mouth and your lips relaxed, and hold the sound.",
  },
  ɪ: {
    example: "sit",
    tip: "Relax your lips and hold your tongue a little lower than for EE. Keep it short.",
  },
  ʊ: {
    example: "put",
    tip: "Round your lips loosely and pull your tongue back a little. Shorter and laxer than in “blue”.",
  },
  ʌ: {
    example: "cup",
    tip: "Open your mouth a little with your tongue in the middle and your lips relaxed. Keep it short.",
  },
  ᵻ: { example: "roses", tip: "Make a very short, weak version of the vowel in “sit”." },
  // Only in a few borrowed words
  iːː: { example: "see", tip: "Spread your lips, raise your tongue high and hold the sound." },
  nʲ: {
    example: "vignette",
    tip: "Press the middle of your tongue against the roof of your mouth and hum, as in “canyon”.",
  },
  o: { example: "a short “oh”", tip: "Round your lips and hold them still, without gliding." },
  "ɑ̃": {
    example: "croissant",
    tip: "Say AH and let the air go through your nose too. Do not add an N.",
  },
  "ɔ̃": {
    example: "bon voyage",
    tip: "Round your lips, say AW and let the air go through your nose too. Do not add an N.",
  },
  ɛː: { example: "a long “bed” vowel", tip: "Open your mouth halfway, tongue forward, and hold it." },
  ɡʲ: {
    example: "argue",
    tip: "Make a G with your tongue a little further forward, moving straight into a Y.",
  },
  ɪː: { example: "a long “sit” vowel", tip: "Relax your lips as for “sit” and hold the sound." },
  ɬ: {
    example: "Llanelli",
    tip: "Hold your tongue as for L and blow air past its sides without your voice.",
  },
};

const BY_ACCENT: Record<Accent, Record<string, Hint>> = {
  "en-GB-RP": {
    eə: {
      example: "hair",
      tip: "Start with the vowel in “bed” and hold it or relax into “uh”. Do not curl your tongue: no R at the end.",
    },
    iə: {
      example: "near",
      tip: "Start near the vowel in “sit”, then relax into “uh”. Do not curl your tongue: no R at the end.",
    },
    ɑː: {
      example: "father, car",
      tip: "Open your jaw wide with your tongue low and far back, and hold it. Any R in the spelling is silent.",
    },
    ɒ: {
      example: "hot",
      tip: "Open your mouth, pull your tongue low and back, and round your lips slightly. Keep it short.",
    },
    ɔː: {
      example: "law, north",
      tip: "Push your lips forward into a firm circle and hold it. Any R in the spelling is silent.",
    },
    ə: {
      example: "about",
      tip: "Relax everything: jaw, tongue and lips. Keep it short and weak, with no R sound.",
    },
    əʊ: {
      example: "go",
      tip: "Start with relaxed, unrounded lips as in “about”, then glide into rounded lips.",
    },
    ɐ: {
      example: "better",
      tip: "Relax your tongue and open your mouth slightly for a short, weak “uh”. An R in the spelling is silent.",
    },
    ɜː: {
      example: "nurse",
      tip: "Keep your tongue flat in the middle of your mouth, lips relaxed, and hold it. Do not curl your tongue for an R.",
    },
    ɪ: {
      example: "sit, happy",
      tip: "Relax your lips and hold your tongue a little lower than for EE. Keep it short.",
    },
    ʌ: {
      example: "cup",
      tip: "Open your mouth more than for “about”, tongue low in the middle, lips relaxed. Keep it short.",
    },
  },
  "en-US-GA": {
    oʊ: {
      example: "go",
      tip: "Start with your lips already rounded and tighten them into the vowel of “put”.",
    },
    ɑː: {
      example: "hot, father",
      tip: "Drop your jaw with your tongue low and flat. Do not round your lips, even when the spelling is O.",
    },
    ɑːɹ: {
      example: "car",
      tip: "Open wide for AH, then pull your tongue back and up for a clear R.",
    },
    ɔː: {
      example: "law",
      tip: "Open your mouth, pull your tongue back and round your lips a little. Less rounded than in British English.",
    },
    ɔːɹ: {
      example: "north",
      tip: "Round your lips, then pull your tongue back and up for a clear R.",
    },
    ɚ: {
      example: "better",
      tip: "Make a short, weak “uh” with your tongue already pulled back for R.",
    },
    ɛɹ: {
      example: "hair",
      tip: "Start with the vowel in “bed”, then pull your tongue back and up for a clear R.",
    },
    ɪɹ: {
      example: "near",
      tip: "Start with the vowel in “sit”, then pull your tongue back and up for a clear R.",
    },
    ʊɹ: {
      example: "tour",
      tip: "Start with the loosely rounded vowel in “put”, then pull your tongue back for a clear R.",
    },
    ɜː: {
      example: "nurse",
      tip: "Bunch or curl your tongue back for R from the very start, and hold it. There is no separate vowel.",
    },
    ɾ: {
      example: "city, better",
      tip: "Tap the ridge behind your upper teeth once, very quickly, with your voice on. It sounds closer to D than T.",
    },
    l: {
      example: "leaf, feel",
      tip: "Put your tongue tip on the ridge behind your upper teeth and pull the back of your tongue back, mostly at the end of words.",
    },
  },
};

export function hintFor(symbol: string, accent: Accent): Hint | null {
  return BY_ACCENT[accent][symbol] ?? SHARED[symbol] ?? null;
}
