import { isSpelling, isUsuallySilent, VOWEL_SYMBOLS } from "./spellings";

/** Neighbouring letters that are pronounced together. */
export interface LetterGroup {
  letters: string;
  /** Indices into the word's phonemes, in order. Empty for silent letters and punctuation. */
  phonemes: number[];
}

const MAX_LETTERS = 5;
const MAX_SOUNDS = 2;

const COST = {
  usuallySilent: 0.25,
  silentVowel: 1,
  silentConsonant: 1.2,
  // Wrong pairs, for spellings that are not in the table.
  sameKind: 2.5,
  otherKind: 4,
  noLetter: 3,
  // Slightly dearer than one spelling per sound, so groups stay as small as possible.
  sharedSpelling: 0.05,
};
/** Above this cost per sound the letters say little about the sounds ("Dr", "TV"). */
const MAX_COST_PER_SOUND = 1.25;

/**
 * Divide a written word into letter groups and give every phoneme to exactly one of them.
 *
 * Finds the cheapest path through letters x phonemes, where listed spellings are free. If no
 * convincing path exists, the whole word becomes one group. Joining `letters` gives the word.
 */
export function alignWord(text: string, phonemes: readonly string[]): LetterGroup[] {
  const word = text.normalize("NFC");
  const letters = Array.from(word, plain);
  const characters = Array.from(word);
  const all: LetterGroup = { letters: word, phonemes: phonemes.map((_, i) => i) };
  if (phonemes.length === 0 || letters.length === 0) return word ? [all] : [];
  if (letters.some((c) => /\p{N}/u.test(c)) || !letters.some(isLetter)) return [all];

  const best = cheapestPath(letters, phonemes);
  if (best.cost > MAX_COST_PER_SOUND * phonemes.length) return [all];

  const groups = best.steps.map(({ i, letterCount, j, soundCount }) => ({
    letters: characters.slice(i, i + letterCount).join(""),
    phonemes: Array.from({ length: soundCount }, (_, k) => j + k),
  }));
  return attachLetterless(groups);
}

interface Step {
  i: number;
  letterCount: number;
  j: number;
  soundCount: number;
}

function cheapestPath(letters: string[], phonemes: readonly string[]) {
  const word = letters.join("");
  const width = phonemes.length + 1;
  const cost = new Float64Array((letters.length + 1) * width).fill(Infinity);
  const arrival: (Step | undefined)[] = [];
  cost[0] = 0;

  for (let i = 0; i <= letters.length; i++) {
    for (let j = 0; j <= phonemes.length; j++) {
      const here = cost[i * width + j]!;
      const step = (letterCount: number, soundCount: number, price: number) => {
        const target = (i + letterCount) * width + j + soundCount;
        if (here + price < cost[target]!) {
          cost[target] = here + price;
          arrival[target] = { i, letterCount, j, soundCount };
        }
      };

      if (i < letters.length) step(1, 0, silentCost(word, i));
      if (j < phonemes.length) step(0, 1, COST.noLetter);
      if (i < letters.length && j < phonemes.length && isLetter(letters[i]!)) {
        const vowel = VOWEL_SYMBOLS.has(phonemes[j]!);
        step(1, 1, isVowel(letters[i]!) === vowel ? COST.sameKind : COST.otherKind);
      }
      for (let m = 1; m <= Math.min(MAX_LETTERS, letters.length - i); m++) {
        const spelling = word.slice(i, i + m);
        for (let n = 1; n <= Math.min(MAX_SOUNDS, phonemes.length - j); n++) {
          if (isSpelling(spelling, phonemes.slice(j, j + n).join(" "))) {
            step(m, n, n === 1 ? 0 : COST.sharedSpelling);
          }
        }
      }
    }
  }

  const steps: Step[] = [];
  for (let at = cost.length - 1; at > 0; ) {
    const step = arrival[at]!;
    steps.unshift(step);
    at = step.i * width + step.j;
  }
  return { cost: cost[cost.length - 1]!, steps };
}

function silentCost(word: string, i: number): number {
  const letter = word[i]!;
  if (!isLetter(letter)) return 0;
  if (isUsuallySilent(word, i)) return COST.usuallySilent;
  return isVowel(letter) ? COST.silentVowel : COST.silentConsonant;
}

/** Give sounds that have no letter of their own to the group before them, or else after. */
function attachLetterless(groups: LetterGroup[]): LetterGroup[] {
  const result: LetterGroup[] = [];
  let waiting: number[] = [];
  for (const group of groups) {
    const previous = result.at(-1);
    if (group.letters === "") {
      if (previous) previous.phonemes.push(...group.phonemes);
      else waiting.push(...group.phonemes);
    } else {
      result.push({ ...group, phonemes: [...waiting, ...group.phonemes] });
      waiting = [];
    }
  }
  return result;
}

/** Lower case without accents, always one UTF-16 unit, so positions match the characters. */
const plain = (character: string) => character.normalize("NFD").toLowerCase()[0]!;
const isLetter = (character: string) => /\p{L}/u.test(character);
const isVowel = (character: string) => /[aeiouy]/.test(character);
