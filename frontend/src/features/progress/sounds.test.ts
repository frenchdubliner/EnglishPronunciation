import { expect, test } from "vitest";
import type { Phoneme, SoundProgress } from "@/contracts";
import { groupSounds } from "./sounds";

const phoneme = (symbol: string, example_word: string): Phoneme => ({
  accent: "en-GB-RP",
  symbol,
  example_word,
});
const sound = (phoneme: string, recent: number, previous: number | null = null): SoundProgress => ({
  phoneme,
  attempts: 1,
  recent_score: recent,
  previous_score: previous,
  next_review_date: "2026-01-01T00:00:00Z",
});

test("groups sounds by score and lists the ones never practised", () => {
  const { practised, untried } = groupSounds(
    [phoneme("θ", "think"), phoneme("s", "see"), phoneme("z", "zoo")],
    [sound("θ", 40), sound("x", 75), sound("s", 90)],
  );
  expect(practised.poor.map((t) => [t.symbol, t.example])).toEqual([["θ", "think"]]);
  expect(practised.close.map((t) => [t.symbol, t.example])).toEqual([["x", null]]);
  expect(practised.good.map((t) => t.symbol)).toEqual(["s"]);
  expect(untried.map((p) => p.symbol)).toEqual(["z"]);
});

test("reports only changes that are large enough to mean something", () => {
  const change = (recent: number, previous: number | null) =>
    groupSounds([], [sound("s", recent, previous)]).practised.good[0]!.change;
  expect([change(90, 78), change(85, 95), change(90, 88), change(90, null)]).toEqual([
    12,
    -10,
    null,
    null,
  ]);
});
