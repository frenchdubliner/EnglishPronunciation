import type { Recorder } from "@/contracts";

/**
 * To implement: getUserMedia -> AudioContext -> AudioWorklet, then resample to 16 kHz
 * and encode 16-bit PCM WAV. Do not use MediaRecorder: it produces WebM/Opus or MP4.
 * getUserMedia only exists on HTTPS pages and on localhost.
 */
export function createRecorder(): Recorder {
  throw new Error("Not implemented: recorder.createRecorder");
}
