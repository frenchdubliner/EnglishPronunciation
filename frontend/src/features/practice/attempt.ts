import type { Attempt, Recorder } from "@/contracts";
import { ApiError } from "@/lib/api-client";
import { gradingMessage, microphoneMessage, requestMessage } from "./messages";

/** Well below the API's limit of 2 MB, which is 62 seconds. */
export const MAX_RECORDING_MS = 30_000;
/** The first attempt after a server start also loads the model. */
const GRADING_TIMEOUT_MS = 90_000;
const FIRST_POLL_MS = 500;
const MAX_POLL_MS = 2_000;

export type AttemptState =
  | { name: "ready" }
  | { name: "starting" }
  | { name: "recording" }
  | { name: "sending" }
  | { name: "grading" }
  | { name: "graded"; attempt: Attempt; recording: Blob }
  | { name: "failed"; message: string; retry: Retry | null };

/** How to continue without recording again. */
export type Retry = "send" | "check";

export interface AttemptOptions {
  createRecorder: () => Recorder;
  submit: (wav: Blob) => Promise<Attempt>;
  get: (attemptId: string) => Promise<Attempt>;
}

/**
 * One exercise's recording, upload and grading, outside React so it can be tested on its own.
 *
 * Every run has a number. Anything that finishes after a newer run has started, or after
 * reset(), is ignored, so an old result can never replace a newer one.
 */
export class AttemptFlow {
  private state: AttemptState = { name: "ready" };
  private readonly listeners = new Set<() => void>();
  private run = 0;
  private recorder: Recorder | null = null;
  private autoStop: ReturnType<typeof setTimeout> | undefined;
  private wav: Blob | null = null;
  private attemptId: string | null = null;

  constructor(private readonly options: AttemptOptions) {}

  readonly subscribe = (listener: () => void) => {
    this.listeners.add(listener);
    return () => void this.listeners.delete(listener);
  };
  readonly getState = () => this.state;
  readonly level = () => this.recorder?.level() ?? 0;

  readonly record = async () => {
    if (!["ready", "graded", "failed"].includes(this.state.name)) return;
    const run = this.begin();
    this.set({ name: "starting" });
    let recorder: Recorder | null = null;
    try {
      recorder = this.options.createRecorder();
      this.recorder = recorder;
      await recorder.start();
    } catch (error) {
      recorder?.cancel();
      if (run === this.run) this.fail(microphoneMessage(error));
      return;
    }
    if (run !== this.run) return recorder.cancel();
    this.autoStop = setTimeout(this.stop, MAX_RECORDING_MS);
    this.set({ name: "recording" });
  };

  readonly stop = async () => {
    const { recorder, run } = this;
    if (this.state.name !== "recording" || !recorder) return;
    clearTimeout(this.autoStop);
    this.set({ name: "sending" });
    try {
      this.wav = await recorder.stop();
    } catch (error) {
      if (run === this.run) this.fail(microphoneMessage(error));
      return;
    }
    if (run === this.run) await this.send(run);
  };

  /** Continue a failed attempt with what is already recorded or submitted. */
  readonly retry = async () => {
    if (this.state.name !== "failed" || !this.state.retry) return;
    const run = ++this.run;
    if (this.state.retry === "check") return this.waitForGrade(run);
    this.set({ name: "sending" });
    await this.send(run);
  };

  /** Back to the start. Releases the microphone and ignores whatever is still running. */
  readonly reset = () => {
    this.begin();
    this.set({ name: "ready" });
  };

  private begin(): number {
    clearTimeout(this.autoStop);
    this.recorder?.cancel();
    this.recorder = null;
    this.wav = null;
    this.attemptId = null;
    return ++this.run;
  }

  private async send(run: number): Promise<void> {
    try {
      const attempt = await this.options.submit(this.wav!);
      if (run !== this.run) return;
      this.attemptId = attempt.id;
    } catch (error) {
      if (run === this.run) this.fail(requestMessage(error), canRetry(error) ? "send" : null);
      return;
    }
    await this.waitForGrade(run);
  }

  private async waitForGrade(run: number): Promise<void> {
    this.set({ name: "grading" });
    const deadline = Date.now() + GRADING_TIMEOUT_MS;
    let delay = FIRST_POLL_MS;
    while (Date.now() < deadline) {
      await new Promise((resolve) => setTimeout(resolve, delay));
      if (run !== this.run) return;
      delay = Math.min(delay * 1.3, MAX_POLL_MS);

      let attempt: Attempt;
      try {
        attempt = await this.options.get(this.attemptId!);
      } catch (error) {
        if (run !== this.run) return;
        if (canRetry(error)) continue; // a lost connection may come back before the deadline
        return this.fail(requestMessage(error));
      }
      if (run !== this.run) return;
      if (attempt.status === "graded" && attempt.result) {
        return this.set({ name: "graded", attempt, recording: this.wav! });
      }
      if (attempt.status !== "pending") return this.fail(gradingMessage(attempt.error_code));
    }
    this.fail("Grading is taking longer than usual. Your recording is saved.", "check");
  }

  private fail(message: string, retry: Retry | null = null): void {
    this.set({ name: "failed", message, retry });
  }

  private set(state: AttemptState): void {
    this.state = state;
    this.listeners.forEach((listener) => listener());
  }
}

/** Connection problems and server faults may pass; a refusal (4xx) or a missing feature will not. */
const canRetry = (error: unknown) =>
  !(error instanceof ApiError) || (error.status >= 500 && error.status !== 501);
