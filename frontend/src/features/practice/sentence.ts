import type { Exercise, PhonemeScore } from "@/contracts";
import { bandOf, type Band } from "@/lib/score";
import { alignWord } from "./align";

/** Letters shown together, with the scores of the sounds they stand for. */
export interface ScoredLetters {
  letters: string;
  scores: PhonemeScore[];
  /** From the lowest score; null for silent letters and before grading. */
  band: Band | null;
}

export type SentencePart =
  | { kind: "gap"; text: string } // spaces and punctuation between words
  | { kind: "word"; index: number; text: string; groups: ScoredLetters[] };

/** The sentence as written, with each word divided into scored letter groups. */
export function scoreSentence(
  exercise: Pick<Exercise, "text" | "words">,
  scores: readonly PhonemeScore[],
): SentencePart[] {
  const byPosition = new Map(scores.map((s) => [`${s.word_index}:${s.phoneme_index}`, s]));
  return splitSentence(exercise).map((part) => {
    if (part.kind === "gap") return part;
    const groups = alignWord(part.text, exercise.words[part.index]!.phonemes).map((group) => {
      const own = group.phonemes.flatMap((p) => byPosition.get(`${part.index}:${p}`) ?? []);
      const lowest = Math.min(...own.map((s) => s.score));
      return { letters: group.letters, scores: own, band: own.length ? bandOf(lowest) : null };
    });
    return { ...part, groups };
  });
}

type Piece = { kind: "gap"; text: string } | { kind: "word"; index: number; text: string };

/**
 * Find the words in the sentence, to keep its punctuation. If they do not match the text exactly,
 * show the words themselves: what is graded matters more than how it was punctuated.
 */
function splitSentence({ text, words }: Pick<Exercise, "text" | "words">): Piece[] {
  const pieces: Piece[] = [];
  let position = 0;
  for (const [index, word] of words.entries()) {
    const start = text.indexOf(word.text, position);
    const gap = text.slice(position, start);
    if (start < 0 || hasLetters(gap)) return joinWords(words);
    if (gap) pieces.push({ kind: "gap", text: gap });
    pieces.push({ kind: "word", index, text: word.text });
    position = start + word.text.length;
  }
  const rest = text.slice(position);
  if (hasLetters(rest)) return joinWords(words);
  if (rest) pieces.push({ kind: "gap", text: rest });
  return pieces;
}

const joinWords = (words: Exercise["words"]): Piece[] =>
  words.flatMap((word, index): Piece[] => [
    ...(index > 0 ? [{ kind: "gap" as const, text: " " }] : []),
    { kind: "word", index, text: word.text },
  ]);

const hasLetters = (text: string) => /[\p{L}\p{N}]/u.test(text);
