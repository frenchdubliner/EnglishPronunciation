import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { createPlayer } from "./player";

class FakeAudio {
  src = "";
  currentTime = 0;
  playbackRate = 1;
  playing = false;
  error = null;
  onended: (() => void) | null = null;
  onerror: (() => void) | null = null;
  onloadedmetadata: (() => void) | null = null;
  play = vi.fn(async () => void (this.playing = true));
  pause = () => void (this.playing = false);
  load = () => {};
  removeAttribute = () => void (this.src = "");
}

let audios: FakeAudio[];
const nth = (index: number) => audios[index]!;
const player = () =>
  createPlayer(() => {
    const audio = new FakeAudio();
    audios.push(audio);
    return audio as unknown as HTMLAudioElement;
  });

beforeEach(() => {
  audios = [];
  vi.useFakeTimers();
});
afterEach(() => vi.useRealTimers());

test("plays only the requested part, at the requested speed", async () => {
  const done = player().play({ source: "/a.wav", startMs: 500, endMs: 900, speed: 0.7 });
  const audio = nth(0);
  expect(audio.playing).toBe(false);
  audio.onloadedmetadata!();
  expect([audio.currentTime, audio.playbackRate, audio.playing]).toEqual([0.5, 0.7, true]);

  audio.currentTime = 0.89;
  vi.advanceTimersByTime(50);
  expect(audio.playing).toBe(true);
  audio.currentTime = 0.9;
  vi.advanceTimersByTime(50);
  expect(audio.playing).toBe(false);
  await done;
});

test("a new clip replaces the old one", async () => {
  const p = player();
  const first = p.play({ source: "/a.wav" });
  nth(0).onloadedmetadata!();
  void p.play({ source: "/b.wav" });
  await first;
  expect([nth(0).playing, nth(1).src]).toEqual([false, "/b.wav"]);
});

test("releases a recording once it was played", async () => {
  const revoke = vi.spyOn(URL, "revokeObjectURL");
  const done = player().play({ source: new Blob(["x"]) });
  const url = nth(0).src;
  expect(url).toMatch(/^blob:/);
  nth(0).onended!();
  await done;
  expect(revoke).toHaveBeenCalledExactlyOnceWith(url);
});

test("rejects when the audio cannot be played", async () => {
  const p = player();
  const broken = p.play({ source: "/missing.wav" });
  nth(0).onerror!();
  await expect(broken).rejects.toThrow("cannot be played");

  const refused = p.play({ source: "/a.wav" });
  nth(1).play.mockRejectedValue(new DOMException("no", "NotAllowedError"));
  nth(1).onloadedmetadata!();
  await expect(refused).rejects.toThrow("no");
  p.stop();
});
