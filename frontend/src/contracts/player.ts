export interface AudioClip {
  /** A URL, or a recording that is still in the browser. */
  source: string | Blob;
  /** Play only this part. */
  startMs?: number;
  endMs?: number;
  /** 1 is normal speed. The voice keeps its pitch. */
  speed?: number;
}

/** Implemented by features/playback, consumed by features/practice. */
export interface Player {
  /**
   * Replaces whatever is playing. Resolves when the clip ends or is stopped, and rejects if it
   * cannot be played. Call it from a click: browsers may refuse sound otherwise.
   */
  play(clip: AudioClip): Promise<void>;
  /** Safe to call at any time. */
  stop(): void;
}
