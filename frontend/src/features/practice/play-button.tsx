import type { AudioClip } from "@/contracts";
import type { Playback } from "./use-playback";

/** Plays a clip; pressing it again stops. */
export function PlayButton({
  id,
  clip,
  playback,
  label,
  description,
}: {
  id: string;
  clip: AudioClip;
  playback: Playback;
  label: string;
  /** For screen readers, when the label alone is not clear. Starts with the label. */
  description?: string;
}) {
  const playing = playback.playing === id;
  return (
    <button
      type="button"
      aria-label={description}
      aria-pressed={playing}
      onClick={() => playback.toggle(id, clip)}
      className="inline-flex items-center gap-2 rounded-full border border-indigo-300 bg-white px-4 py-2 text-sm font-semibold text-indigo-800 hover:bg-indigo-50 focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-indigo-600 aria-pressed:bg-indigo-100"
    >
      <svg aria-hidden viewBox="0 0 12 12" className="size-3 fill-current">
        {playing ? <rect x="1" y="1" width="10" height="10" /> : <path d="M2 0.5 11 6 2 11.5Z" />}
      </svg>
      {label}
    </button>
  );
}
