import { describe, expect, it } from "vitest";
import { loudness } from "./recorder";
import { resample } from "./resample";
import { encodeWav } from "./wav";

const sine = (hz: number, rate: number, seconds = 0.5, amplitude = 0.5) =>
  Float32Array.from({ length: rate * seconds }, (_, i) =>
    amplitude * Math.sin((2 * Math.PI * hz * i) / rate),
  );

const rms = (samples: Float32Array) =>
  Math.sqrt(samples.reduce((sum, x) => sum + x * x, 0) / samples.length);

/** Without the first and last 10 ms, where the filter runs over the edge. */
const middle = (samples: Float32Array) => samples.subarray(160, samples.length - 160);

describe("resample", () => {
  it.each([48_000, 44_100, 96_000, 22_050, 8_000])("keeps speech from %i Hz intact", (rate) => {
    const output = resample(sine(1_000, rate), rate, 16_000);
    expect(output.length).toBe(8_000);
    // Same frequency, phase and volume as the same tone generated at 16 kHz.
    const expected = middle(sine(1_000, 16_000));
    middle(output).forEach((sample, i) => expect(sample).toBeCloseTo(expected[i]!, 2));
  });

  it("keeps high consonant frequencies", () => {
    const output = middle(resample(sine(6_500, 48_000), 48_000, 16_000));
    expect(rms(output)).toBeCloseTo(0.5 / Math.SQRT2, 2);
  });

  it.each([8_100, 10_000, 15_000, 20_000])("removes %i Hz instead of aliasing it", (hz) => {
    for (const rate of [44_100, 48_000]) {
      const output = middle(resample(sine(hz, rate), rate, 16_000));
      expect(rms(output)).toBeLessThan(0.001);
    }
  });

  it("copes with empty and very short input", () => {
    expect(resample(new Float32Array(0), 48_000, 16_000)).toHaveLength(0);
    expect(resample(new Float32Array(3), 48_000, 16_000)).toHaveLength(1);
  });

  it("copies when the rate already matches", () => {
    const input = sine(440, 16_000);
    const output = resample(input, 16_000, 16_000);
    expect(output).toEqual(input);
    expect(output).not.toBe(input);
  });
});

describe("encodeWav", () => {
  const view = new DataView(encodeWav(Float32Array.of(0, 1, -1, 2, -2, 0.5), 16_000));
  const ascii = (offset: number, length: number) =>
    String.fromCharCode(...new Uint8Array(view.buffer, offset, length));

  it("writes a 16 kHz mono 16-bit PCM header", () => {
    expect([ascii(0, 4), ascii(8, 8), ascii(36, 4)]).toEqual(["RIFF", "WAVEfmt ", "data"]);
    expect(view.getUint32(4, true)).toBe(view.byteLength - 8);
    expect(view.getUint16(20, true)).toBe(1);
    expect(view.getUint16(22, true)).toBe(1);
    expect(view.getUint32(24, true)).toBe(16_000);
    expect(view.getUint32(28, true)).toBe(32_000);
    expect(view.getUint16(32, true)).toBe(2);
    expect(view.getUint16(34, true)).toBe(16);
    expect(view.getUint32(40, true)).toBe(12);
  });

  it("limits samples instead of wrapping around", () => {
    const samples = Array.from({ length: 6 }, (_, i) => view.getInt16(44 + 2 * i, true));
    expect(samples).toEqual([0, 32_767, -32_767, 32_767, -32_767, 16_384]);
  });
});

describe("loudness", () => {
  it("goes from 0 for silence to 1 for loud speech", () => {
    expect(loudness(new Float32Array(100))).toBe(0);
    expect(loudness(new Float32Array(0))).toBe(0);
    expect(loudness(sine(200, 16_000, 0.1, 0.03))).toBeGreaterThan(0.3);
    expect(loudness(sine(200, 16_000, 0.1, 1))).toBe(1);
  });
});
