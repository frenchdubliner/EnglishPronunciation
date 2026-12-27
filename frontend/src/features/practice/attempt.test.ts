import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import type { Attempt, Recorder } from "@/contracts";
import { ApiError } from "@/lib/api-client";
import { AttemptFlow, MAX_RECORDING_MS } from "./attempt";

const attempt = (id: string, changes: Partial<Attempt> = {}): Attempt => ({
  id,
  exercise_id: "e",
  status: "pending",
  created_at: "2026-12-27T12:00:00Z",
  result: null,
  xp_awarded: null,
  new_level: null,
  error_code: null,
  ...changes,
});
const graded = (id: string) =>
  attempt(id, {
    status: "graded",
    xp_awarded: 15,
    result: { overall: 85, pronunciation: 85, prosody: null, phonemes: [], model_version: "t" },
  });

function setup() {
  const recorder = {
    start: vi.fn<Recorder["start"]>(async () => {}),
    stop: vi.fn<Recorder["stop"]>(async () => new Blob(["wav"])),
    level: vi.fn(() => 0.5),
    cancel: vi.fn(),
  };
  const submit = vi.fn(async () => attempt("a"));
  const get = vi.fn(async (id: string) => graded(id));
  const createRecorder = vi.fn(() => recorder);
  const flow = new AttemptFlow({ createRecorder, submit, get });
  return { flow, recorder, createRecorder, submit, get };
}

beforeEach(() => void vi.useFakeTimers());
afterEach(() => void vi.useRealTimers());

describe("AttemptFlow", () => {
  it("records, submits and polls until graded", async () => {
    const { flow, get } = setup();
    get.mockResolvedValueOnce(attempt("a"));
    const names: string[] = [];
    flow.subscribe(() => names.push(flow.getState().name));
    await flow.record();
    void flow.stop();
    await vi.advanceTimersByTimeAsync(5_000);
    expect(names).toEqual(["starting", "recording", "sending", "grading", "graded"]);
    expect(get).toHaveBeenCalledTimes(2);
  });

  it("ignores double clicks", async () => {
    const { flow, createRecorder, submit } = setup();
    await Promise.all([flow.record(), flow.record()]);
    void flow.stop();
    void flow.stop();
    void flow.record();
    await vi.advanceTimersByTimeAsync(5_000);
    expect(createRecorder).toHaveBeenCalledTimes(1);
    expect(submit).toHaveBeenCalledTimes(1);
  });

  it("stops by itself before the upload limit", async () => {
    const { flow, recorder } = setup();
    await flow.record();
    await vi.advanceTimersByTimeAsync(MAX_RECORDING_MS - 1);
    expect(recorder.stop).not.toHaveBeenCalled();
    await vi.advanceTimersByTimeAsync(1);
    expect(recorder.stop).toHaveBeenCalledTimes(1);
  });

  it("ignores a result that arrives after a reset", async () => {
    const { flow, get } = setup();
    let answer: (value: Attempt) => void = () => {};
    get.mockReturnValueOnce(new Promise((resolve) => (answer = resolve)));
    await flow.record();
    void flow.stop();
    await vi.advanceTimersByTimeAsync(1_000);
    flow.reset();
    await flow.record();
    answer(graded("old"));
    await vi.advanceTimersByTimeAsync(1_000);
    expect(flow.getState().name).toBe("recording");
  });

  it("releases the microphone when cancelled during the permission prompt", async () => {
    const { flow, recorder } = setup();
    let allow: () => void = () => {};
    recorder.start.mockReturnValueOnce(new Promise((resolve) => (allow = resolve)));
    const recording = flow.record();
    flow.reset();
    recorder.cancel.mockClear();
    allow();
    await recording;
    expect(recorder.cancel).toHaveBeenCalled();
    expect(flow.getState().name).toBe("ready");
  });

  it("explains a blocked microphone and allows another try", async () => {
    const { flow, recorder } = setup();
    recorder.start.mockRejectedValueOnce(new DOMException("", "NotAllowedError"));
    await flow.record();
    expect(flow.getState()).toMatchObject({ name: "failed", retry: null });
    expect(flow.getState()).toHaveProperty("message", expect.stringContaining("blocked"));
    expect(recorder.cancel).toHaveBeenCalled();
    await flow.record();
    expect(flow.getState().name).toBe("recording");
  });

  it("sends the same recording again after a lost connection", async () => {
    const { flow, recorder, submit } = setup();
    submit.mockRejectedValueOnce(new TypeError("Failed to fetch"));
    await flow.record();
    await flow.stop();
    expect(flow.getState()).toMatchObject({ name: "failed", retry: "send" });
    void flow.retry();
    await vi.advanceTimersByTimeAsync(1_000);
    expect(flow.getState().name).toBe("graded");
    expect(recorder.stop).toHaveBeenCalledTimes(1);
    expect(submit).toHaveBeenCalledTimes(2);
  });

  it("does not offer to repeat a request the server refuses", async () => {
    const { flow, submit } = setup();
    submit.mockRejectedValueOnce(new ApiError(501, "not_implemented", ""));
    await flow.record();
    await flow.stop();
    expect(flow.getState()).toMatchObject({ name: "failed", retry: null });
  });

  it("survives failed polls, and gives up after the time limit", async () => {
    const { flow, get } = setup();
    get.mockRejectedValueOnce(new TypeError("Failed to fetch"));
    get.mockImplementation(async (id) => attempt(id));
    await flow.record();
    void flow.stop();
    await vi.advanceTimersByTimeAsync(80_000);
    expect(flow.getState().name).toBe("grading");
    await vi.advanceTimersByTimeAsync(15_000);
    expect(flow.getState()).toMatchObject({ name: "failed", retry: "check" });

    get.mockImplementation(async (id) => graded(id));
    void flow.retry();
    await vi.advanceTimersByTimeAsync(1_000);
    expect(flow.getState().name).toBe("graded");
  });

  it.each(["invalid_audio", "too_short", "no_speech", "clipped", "internal_error", "new_code"])(
    "explains %s",
    async (error_code) => {
      const { flow, get } = setup();
      get.mockResolvedValueOnce(attempt("a", { status: "failed", error_code }));
      await flow.record();
      void flow.stop();
      await vi.advanceTimersByTimeAsync(1_000);
      const state = flow.getState();
      expect(state.name === "failed" && state.message.length).toBeGreaterThan(20);
    },
  );
});
