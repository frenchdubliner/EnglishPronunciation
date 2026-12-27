import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import type { Accent } from "@/contracts";
import { hintFor } from "./hints";

/** Symbols in one dictionary of the grader's source, from its opening line to its closing one. */
function symbolsIn(source: string, start: string, end: RegExp): string[] {
  const from = source.indexOf(start);
  if (from < 0) throw new Error(`${start} not found in phonemes.py`);
  const body = source.slice(from).split(end)[0]!;
  return [...body.matchAll(/^\s+"([^"]+)": "/gm)].map((match) => match[1]!);
}

describe("hintFor", () => {
  const path = "../../../../backend/app/modules/grading/phonemes.py";
  const source = readFileSync(new URL(path, import.meta.url), "utf8");
  const shared = symbolsIn(source, "_SHARED = {", /^}/m);
  const accents: [Accent, string][] = [
    ["en-GB-RP", "Accent.EN_GB_RP: {"],
    ["en-US-GA", "Accent.EN_US_GA: {"],
  ];

  it.each(accents)("has a hint for every sound the grader knows in %s", (accent, start) => {
    const own = symbolsIn(source, start, /^ {4}}/m);
    expect(shared.length).toBeGreaterThan(40);
    expect(own.length).toBeGreaterThan(5);
    const missing = [...shared, ...own].filter((symbol) => !hintFor(symbol, accent)?.tip);
    expect(missing).toEqual([]);
  });

  it("differs by accent where the mouth does", () => {
    expect(hintFor("ɜː", "en-GB-RP")).not.toEqual(hintFor("ɜː", "en-US-GA"));
    expect(hintFor("?", "en-GB-RP")).toBeNull();
  });
});
