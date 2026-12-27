import { describe, expect, it } from "vitest";
import { bandOf, formatScore } from "./score";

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
