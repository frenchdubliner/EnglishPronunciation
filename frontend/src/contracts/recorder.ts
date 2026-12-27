/** Implemented by features/recorder, consumed by features/practice. */
export interface Recorder {
  /** Ask for the microphone and start capturing. Rejects if permission is denied. */
  start(): Promise<void>;
  /** Stop and return a 16 kHz mono 16-bit PCM WAV, the only format the API accepts. */
  stop(): Promise<Blob>;
  /** Current loudness from 0 to 1, for a live meter. 0 when not recording. */
  level(): number;
  /** Stop without a result and release the microphone. Safe to call at any time. */
  cancel(): void;
}
