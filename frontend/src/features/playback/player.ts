import type { Player } from "@/contracts";

/** `timeupdate` events come 4 times a second: too late for the end of a word. */
const CHECK_END_MS = 10;

/** Uses an <audio> element, because Web Audio cannot slow speech down without lowering it. */
export function createPlayer(createAudio: () => HTMLAudioElement = () => new Audio()): Player {
  let stopCurrent = () => {};

  return {
    play(clip) {
      stopCurrent();
      return new Promise<void>((resolve, reject) => {
        const audio = createAudio();
        const { source } = clip;
        const url = typeof source === "string" ? source : URL.createObjectURL(source);
        let timer: ReturnType<typeof setInterval> | undefined;
        let finished = false;

        const finish = (error?: unknown) => {
          if (finished) return;
          finished = true;
          clearInterval(timer);
          audio.pause();
          audio.onended = audio.onerror = audio.onloadedmetadata = null;
          audio.removeAttribute("src"); // stops a download that is still running
          if (typeof source !== "string") URL.revokeObjectURL(url);
          if (error === undefined) resolve();
          else reject(error);
        };
        stopCurrent = () => finish();

        audio.onended = () => finish();
        audio.onerror = () => finish(audio.error ?? new Error("The audio cannot be played"));
        audio.onloadedmetadata = () => {
          if (clip.startMs) audio.currentTime = clip.startMs / 1000;
          audio.playbackRate = clip.speed ?? 1; // loading resets it
          const { endMs } = clip;
          if (endMs !== undefined) {
            timer = setInterval(() => {
              if (audio.currentTime * 1000 >= endMs) finish();
            }, CHECK_END_MS);
          }
          // Starts here and not earlier, so the beginning of the file is never heard first.
          audio.play().catch(finish);
        };
        audio.preload = "auto";
        audio.src = url;
        audio.load();
      });
    },
    stop: () => stopCurrent(),
  };
}
