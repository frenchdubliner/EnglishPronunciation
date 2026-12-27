import type { Progress } from "@/contracts";

/** One state of the XP bar. */
export interface XpFrame {
  level: number;
  xp: number;
  size: number;
  /** Show without animating, because the bar starts again at the left. */
  jump: boolean;
}

export const frameOf = (progress: Progress, jump = false): XpFrame => ({
  level: progress.level,
  xp: progress.xp_into_level,
  size: progress.xp_for_next_level,
  jump,
});

/**
 * What the bar shows, one after the other, to get from its current state to `progress`.
 * On a level-up it fills up, empties at the new level, and then fills to the new value.
 */
export function xpFrames(shown: XpFrame, progress: Progress): XpFrame[] {
  const target = frameOf(progress);
  if (target.level > shown.level) {
    return [
      { ...shown, xp: shown.size, jump: false },
      { ...target, xp: 0, jump: true },
      target,
    ];
  }
  if (target.level < shown.level || target.xp < shown.xp) return [{ ...target, jump: true }];
  return target.xp === shown.xp ? [] : [target];
}
