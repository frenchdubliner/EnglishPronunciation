/** Taps on each side of the centre, counted in zero crossings of the sinc. */
const ZERO_CROSSINGS = 32;
/** Kaiser window shape: about 70 dB of attenuation above the cutoff. */
const KAISER_BETA = 6.8;
/** Cutoff as a share of the lower Nyquist frequency; the filter is fully closed at 1. */
const ROLLOFF = 0.93;

/**
 * Convert mono samples to another rate with a windowed-sinc low-pass filter.
 *
 * Without the filter, sounds above half the new rate (much of /s/ and /ʃ/ at 48 kHz) would fold
 * back into the speech band as noise.
 */
export function resample(input: Float32Array, fromRate: number, toRate: number): Float32Array {
  const from = Math.round(fromRate);
  const to = Math.round(toRate);
  if (from <= 0 || to <= 0) throw new RangeError("Sample rates must be positive");
  if (from === to) return input.slice();

  // Output sample n sits at input position n * step / phases. Only `phases` different
  // fractional positions occur, so their filters are computed once.
  const divisor = gcd(from, to);
  const step = from / divisor;
  const phases = to / divisor;
  const cutoff = Math.min(1, to / from) * ROLLOFF;
  const reach = Math.ceil(ZERO_CROSSINGS / cutoff);
  const filters: Float32Array[] = [];

  const output = new Float32Array(Math.floor((input.length * to) / from));
  for (let n = 0; n < output.length; n++) {
    const phase = (n * step) % phases;
    const centre = (n * step - phase) / phases;
    const filter = (filters[phase] ??= lowPass(phase / phases, cutoff, reach));
    const first = centre - reach + 1;
    let sum = 0;
    for (let i = Math.max(0, -first); i < filter.length && first + i < input.length; i++) {
      sum += input[first + i]! * filter[i]!;
    }
    output[n] = sum;
  }
  return output;
}

/** Filter for an output sample lying `fraction` of the way between two input samples. */
function lowPass(fraction: number, cutoff: number, reach: number): Float32Array {
  const taps = new Float32Array(2 * reach);
  let total = 0;
  for (let i = 0; i < taps.length; i++) {
    const distance = i - reach + 1 - fraction;
    const x = Math.PI * cutoff * distance;
    const window = bessel(KAISER_BETA * Math.sqrt(Math.max(0, 1 - (distance / reach) ** 2)));
    const tap = (x === 0 ? 1 : Math.sin(x) / x) * window;
    taps[i] = tap;
    total += tap;
  }
  // Keep the volume unchanged.
  return taps.map((tap) => tap / total);
}

/** Modified Bessel function of the first kind, order 0. */
function bessel(x: number): number {
  let sum = 1;
  let term = 1;
  for (let k = 1; term > sum * 1e-10; k++) {
    term *= (x / (2 * k)) ** 2;
    sum += term;
  }
  return sum;
}

function gcd(a: number, b: number): number {
  return b === 0 ? a : gcd(b, a % b);
}
