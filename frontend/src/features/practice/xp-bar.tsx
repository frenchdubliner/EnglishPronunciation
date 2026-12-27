import { useEffect, useEffectEvent, useState } from "react";
import type { Progress } from "@/contracts";
import { frameOf, xpFrames } from "./xp";

const FILL_MS = 700;
/** Long enough for the browser to paint the empty bar before it fills again. */
const JUMP_MS = 60;

export function XpBar({ progress }: { progress: Progress }) {
  const [shown, setShown] = useState(() => frameOf(progress, true));

  const framesTo = useEffectEvent((target: Progress) => {
    if (!matchMedia("(prefers-reduced-motion: reduce)").matches) return xpFrames(shown, target);
    return [frameOf(target, true)];
  });
  useEffect(() => {
    let at = 0;
    const timers = framesTo(progress).map((frame) => {
      const timer = setTimeout(() => setShown(frame), at);
      at += frame.jump ? JUMP_MS : FILL_MS;
      return timer;
    });
    return () => timers.forEach(clearTimeout);
  }, [progress]);

  const { level, xp, size, jump } = shown;
  return (
    <div className="min-w-0 flex-1">
      <div className="flex flex-wrap items-baseline justify-between gap-x-3 text-sm">
        <span className="font-semibold">Level {level}</span>
        <span className="text-slate-600 tabular-nums">
          {xp} / {size} XP
          {progress.streak_days > 0 && ` · ${progress.streak_days}-day streak`}
        </span>
      </div>
      <div
        role="progressbar"
        aria-label={`Progress to level ${progress.level + 1}`}
        aria-valuemin={0}
        aria-valuemax={progress.xp_for_next_level}
        aria-valuenow={progress.xp_into_level}
        aria-valuetext={`${progress.xp_into_level} of ${progress.xp_for_next_level} XP`}
        className="mt-1.5 h-3 overflow-hidden rounded-full bg-slate-200"
      >
        <div
          className="h-full rounded-full bg-indigo-600 transition-[width] ease-out"
          style={{ width: `${(100 * xp) / size}%`, transitionDuration: jump ? "0s" : `${FILL_MS}ms` }}
        />
      </div>
    </div>
  );
}
