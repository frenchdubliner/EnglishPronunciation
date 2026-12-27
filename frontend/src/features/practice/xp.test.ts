import { describe, expect, it } from "vitest";
import type { Progress } from "@/contracts";
import { frameOf, xpFrames } from "./xp";

const progress = (level: number, into: number): Progress => ({
  level,
  xp_total: 50 * level * (level - 1) + into,
  xp_into_level: into,
  xp_for_next_level: 100 * level,
  streak_days: 1,
  last_active_on: "2026-12-27",
});
const steps = (from: Progress, to: Progress) =>
  xpFrames(frameOf(from), to).map((f) => [f.level, f.xp / f.size, f.jump]);

describe("xpFrames", () => {
  it("grows within a level", () => {
    expect(steps(progress(1, 40), progress(1, 55))).toEqual([[1, 0.55, false]]);
  });

  it("fills, empties and fills again on a level-up", () => {
    expect(steps(progress(1, 95), progress(2, 10))).toEqual([
      [1, 1, false],
      [2, 0, true],
      [2, 0.05, false],
    ]);
  });

  it("starts the next level empty when the XP matches exactly", () => {
    expect(steps(progress(1, 80), progress(2, 0)).at(-1)).toEqual([2, 0, false]);
  });

  it("does nothing without a change and never animates backwards", () => {
    expect(steps(progress(2, 10), progress(2, 10))).toEqual([]);
    expect(steps(progress(2, 10), progress(1, 90))).toEqual([[1, 0.9, true]]);
  });
});
