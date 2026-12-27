import { expect, test } from "vitest";
import type { Exercise, PhonemeScore } from "@/contracts";
import { correctWord, learnerWord } from "./clips";

const word = (text: string, start_ms?: number, end_ms?: number) => ({
  text,
  phonemes: ["x"],
  reference_span: start_ms === undefined ? null : { start_ms, end_ms: end_ms! },
});
const exercise = (...words: ReturnType<typeof word>[]) => ({ words }) as unknown as Exercise;
const score = (word_index: number, start_ms: number, end_ms: number) =>
  ({ word_index, start_ms, end_ms }) as PhonemeScore;

test("a word gets a margin, but hardly any of its neighbours", () => {
  const e = exercise(word("we", 50, 200), word("like", 220, 500), word("it", 1000, 1100));
  const clip = (i: number) => correctWord(e, "/a.wav", i);
  expect(clip(0)).toEqual({ source: "/a.wav", startMs: 0, endMs: 270 });
  expect(clip(1)).toEqual({ source: "/a.wav", startMs: 150, endMs: 700 });
  expect(clip(2)).toEqual({ source: "/a.wav", startMs: 920, endMs: 1300 });
});

test("there is no clip without a reference recording", () => {
  expect(correctWord(exercise(word("we")), "/a.wav", 0)).toBeNull();
});

test("the learner's word covers all of its sounds", () => {
  const recording = new Blob();
  const scores = [score(0, 100, 200), score(0, 200, 300), score(1, 400, 450)];
  const clip = learnerWord(exercise(word("we"), word("like")), scores, recording, 0);
  expect(clip).toEqual({ source: recording, startMs: 20, endMs: 450 });
});
