import type { Recorder } from "@/contracts";
import { resample } from "./resample";
import { encodeWav } from "./wav";

const OUTPUT_RATE = 16_000; // the only rate the API accepts
/** Safety net below the 2 MB upload limit (62 s), in case the caller never stops. */
const MAX_SECONDS = 50;
/** People press stop while finishing the last sound, so keep listening this long. */
const TAIL_MS = 150;
const FIRST_AUDIO_TIMEOUT_MS = 5_000;

/** Runs on the audio thread: mixes to mono and posts blocks, then null after a flush. */
const WORKLET = `
registerProcessor("capture", class extends AudioWorkletProcessor {
  constructor() {
    super();
    this.block = new Float32Array(1024);
    this.used = 0;
    this.done = false;
    this.port.onmessage = () => {
      this.send();
      this.port.postMessage(null);
      this.done = true;
    };
  }
  send() {
    if (this.used === 0) return;
    const part = this.block.slice(0, this.used);
    this.port.postMessage(part, [part.buffer]);
    this.used = 0;
  }
  process([channels]) {
    if (this.done) return false;
    const length = channels.length ? channels[0].length : 0;
    for (let i = 0; i < length; i++) {
      let sum = 0;
      for (const channel of channels) sum += channel[i];
      this.block[this.used++] = sum / channels.length;
      if (this.used === this.block.length) this.send();
    }
    return true;
  }
});`;

/**
 * Failures are DOMExceptions with the browser's own names: SecurityError (not HTTPS),
 * NotAllowedError, NotFoundError, NotReadableError, and AbortError after cancel().
 */
export function createRecorder(): Recorder {
  let session: Session | null = null;

  return {
    async start() {
      session?.release();
      const current = new Session();
      session = current;
      try {
        await current.open();
      } catch (error) {
        current.release();
        if (session === current) session = null;
        throw error;
      }
    },
    async stop() {
      const current = session;
      if (!current) throw new DOMException("Not recording", "InvalidStateError");
      try {
        const samples = await current.finish();
        const wav = encodeWav(resample(samples, current.sampleRate, OUTPUT_RATE), OUTPUT_RATE);
        return new Blob([wav], { type: "audio/wav" });
      } finally {
        current.release();
        if (session === current) session = null;
      }
    },
    level: () => session?.level ?? 0,
    cancel() {
      session?.release();
      session = null;
    },
  };
}

/** One recording, from asking for the microphone to releasing it. */
class Session {
  level = 0;
  sampleRate = 0;
  private released = false;
  private stream: MediaStream | null = null;
  private context: AudioContext | null = null;
  private capture: AudioWorkletNode | null = null;
  private chunks: Float32Array[] = [];
  private length = 0;
  private abort: (reason: DOMException) => void = () => {};
  /** Rejects on release, so nothing waits for audio that will never come. */
  private readonly aborted = new Promise<never>((_, reject) => {
    this.abort = reject;
  });

  constructor() {
    this.aborted.catch(() => {}); // not an unhandled rejection when nobody is waiting
  }

  async open(): Promise<void> {
    if (!navigator.mediaDevices?.getUserMedia || typeof AudioWorkletNode === "undefined") {
      throw new DOMException("Recording needs HTTPS and a current browser", "SecurityError");
    }
    // Created before waiting, while the browser still sees the click that allows audio.
    const context = new AudioContext();
    this.context = context;
    this.sampleRate = context.sampleRate;
    void context.resume();

    const stream = await navigator.mediaDevices.getUserMedia({
      audio: {
        channelCount: 1,
        // Both are made for calls and distort or remove consonants.
        echoCancellation: false,
        noiseSuppression: false,
        autoGainControl: true,
      },
    });
    this.stream = stream;
    if (this.released) {
      this.release(); // cancelled while the permission prompt was open
      throw new DOMException("Recording was cancelled", "AbortError");
    }

    // A Blob URL, because the Docker image does not ship a `public` folder.
    const url = URL.createObjectURL(new Blob([WORKLET], { type: "text/javascript" }));
    try {
      await this.orAborted(context.audioWorklet.addModule(url));
    } finally {
      URL.revokeObjectURL(url);
    }

    const capture = new AudioWorkletNode(context, "capture");
    this.capture = capture;
    const firstAudio = new Promise<void>((resolve) => {
      capture.port.onmessage = ({ data }: MessageEvent<Float32Array>) => {
        this.add(data);
        resolve();
      };
    });
    context.createMediaStreamSource(stream).connect(capture);
    // Its output is silent, but some browsers only run nodes that lead to the destination.
    capture.connect(context.destination);

    // Resolve only once sound arrives, so the caller never says "speak now" too early.
    await this.orAborted(withTimeout(firstAudio, FIRST_AUDIO_TIMEOUT_MS));
  }

  async finish(): Promise<Float32Array> {
    const { capture } = this;
    if (!capture) throw new DOMException("Not recording", "InvalidStateError");
    if (this.stream?.getAudioTracks().some((track) => track.readyState === "ended")) {
      throw new DOMException("The microphone was disconnected", "NotReadableError");
    }
    await this.orAborted(new Promise((resolve) => setTimeout(resolve, TAIL_MS)));

    const flushed = new Promise<void>((resolve) => {
      capture.port.onmessage = ({ data }: MessageEvent<Float32Array | null>) => {
        if (data) this.add(data);
        else resolve();
      };
    });
    capture.port.postMessage("flush");
    await this.orAborted(withTimeout(flushed, FIRST_AUDIO_TIMEOUT_MS));

    const samples = new Float32Array(this.length);
    let offset = 0;
    for (const chunk of this.chunks) {
      samples.set(chunk, offset);
      offset += chunk.length;
    }
    return samples;
  }

  release(): void {
    this.released = true;
    this.level = 0;
    this.abort(new DOMException("Recording was cancelled", "AbortError"));
    if (this.capture) this.capture.port.onmessage = null;
    this.capture?.disconnect();
    this.stream?.getTracks().forEach((track) => track.stop());
    if (this.context && this.context.state !== "closed") void this.context.close();
    this.chunks = [];
    this.length = 0;
  }

  private add(chunk: Float32Array): void {
    this.level = loudness(chunk);
    if (this.length >= MAX_SECONDS * this.sampleRate) return;
    this.chunks.push(chunk);
    this.length += chunk.length;
  }

  private orAborted<T>(promise: Promise<T>): Promise<T> {
    return Promise.race([promise, this.aborted]);
  }
}

/** Root mean square on a decibel scale: 0 at -60 dB or below, 1 at -10 dB or above. */
export function loudness(samples: Float32Array): number {
  let sum = 0;
  for (const sample of samples) sum += sample * sample;
  const decibels = 10 * Math.log10(sum / Math.max(1, samples.length));
  return Math.max(0, Math.min(1, (decibels + 60) / 50));
}

function withTimeout<T>(promise: Promise<T>, ms: number): Promise<T> {
  return new Promise((resolve, reject) => {
    const timer = setTimeout(
      () => reject(new DOMException("The microphone sends no audio", "NotReadableError")),
      ms,
    );
    promise.then(resolve, reject).finally(() => clearTimeout(timer));
  });
}
