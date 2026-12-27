import { describe, expect, it } from "vitest";
import type { PhonemeScore } from "@/contracts";
import { bandOf, formatScore, weakestSounds } from "./score";
import { scoreSentence } from "./sentence";

const score = (word: number, phoneme: number, expected: string, value: number): PhonemeScore => ({
  word_index: word,
  phoneme_index: phoneme,
  expected,
  heard: expected,
  score: value,
  start_ms: 0,
  end_ms: 10,
});

describe("bandOf", () => {
  it.each([
    [100, "good"],
    [80.1, "good"],
    [80, "close"],
    [70, "close"],
    [69.9, "poor"],
    [0, "poor"],
  ])("puts %d in %s", (value, band) => expect(bandOf(value)).toBe(band));
});

describe("formatScore", () => {
  it.each([
    [80, "80"],
    [80.4, "80.4"],
    [80.01, "80.1"],
    [69.99, "69.9"],
    [100, "100"],
  ])("shows %d as %s", (value, text) => expect(formatScore(value)).toBe(text));
});

describe("weakestSounds", () => {
  it("lists each failing sound once, worst first", () => {
    const scores = [
      score(0, 0, "θ", 60),
      score(0, 1, "ɪ", 95),
      score(1, 0, "θ", 20),
      score(1, 1, "ɹ", 75),
      score(1, 2, "s", 50),
    ];
    expect(weakestSounds(scores, 2).map((s) => [s.expected, s.score])).toEqual([
      ["θ", 20],
      ["s", 50],
    ]);
  });
});

describe("scoreSentence", () => {
  const words = [
    { text: "Six", phonemes: ["s", "ɪ", "k", "s"] },
    { text: "knives", phonemes: ["n", "aɪ", "v", "z"] },
  ];

  it("colours letters by their lowest sound and leaves silent letters neutral", () => {
    const parts = scoreSentence({ text: "“Six knives!”", words }, [
      score(0, 0, "s", 90),
      score(0, 1, "ɪ", 80),
      score(0, 2, "k", 95),
      score(0, 3, "s", 40),
      score(1, 0, "n", 90),
    ]);
    expect(parts.map((p) => p.text)).toEqual(["“", "Six", " ", "knives", "!”"]);
    const bands = parts.flatMap((p) =>
      p.kind === "word" ? p.groups.map((g) => [g.letters, g.band, g.scores.length]) : [],
    );
    expect(bands).toEqual([
      ["S", "good", 1],
      ["i", "close", 1],
      ["x", "poor", 2],
      ["k", null, 0],
      ["n", "good", 1],
      ["i", null, 0],
      ["v", null, 0],
      ["e", null, 0],
      ["s", null, 0],
    ]);
  });

  it("shows the graded words when they do not match the text", () => {
    const text = (sentence: string) =>
      scoreSentence({ text: sentence, words }, [])
        .map((p) => p.text)
        .join("");
    expect(text("6 knives")).toBe("Six knives");
    expect(text("Six sharp knives")).toBe("Six knives");
    expect(text("Six knives today")).toBe("Six knives");
  });
});
