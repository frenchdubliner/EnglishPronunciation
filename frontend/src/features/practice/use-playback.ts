import { useEffect, useRef, useState } from "react";
import type { AudioClip, Player } from "@/contracts";

export interface Playback {
  /** Id of the button whose clip is playing. */
  playing: string | null;
  failed: boolean;
  toggle: (id: string, clip: AudioClip) => void;
  stop: () => void;
}

/** One clip at a time for a whole exercise. */
export function usePlayback(createPlayer: () => Player): Playback {
  const [player] = useState(createPlayer);
  const [playing, setPlaying] = useState<string | null>(null);
  const [failed, setFailed] = useState(false);
  const run = useRef(0);
  useEffect(() => () => player.stop(), [player]);

  const stop = () => {
    run.current++;
    player.stop();
    setPlaying(null);
  };
  const toggle = async (id: string, clip: AudioClip) => {
    if (playing === id) return stop();
    const mine = ++run.current;
    setPlaying(id);
    setFailed(false);
    let ok = true;
    try {
      await player.play(clip);
    } catch {
      ok = false;
    }
    if (mine !== run.current) return; // replaced by another clip
    setPlaying(null);
    setFailed(!ok);
  };
  return { playing, failed, toggle: (id, clip) => void toggle(id, clip), stop };
}
