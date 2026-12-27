import { useEffect, useRef } from "react";

const BARS = 32;
const STEP_MS = 60;
const REDUCED_MOTION_STEP_MS = 300;

/** Bars that show the loudness of the last two seconds. `level` returns 0 to 1. */
export function LevelMeter({ level }: { level: () => number }) {
  const container = useRef<HTMLDivElement>(null);

  // Written straight to the DOM: rendering React 16 times a second would be wasteful.
  useEffect(() => {
    const bars = Array.from(container.current!.children) as HTMLElement[];
    const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
    const history = new Array<number>(BARS).fill(0);
    const timer = setInterval(
      () => {
        history.push(level());
        history.shift();
        // With reduced motion the bars do not travel: they all show the current level.
        bars.forEach((bar, i) => {
          const value = reduced ? history[BARS - 1]! : history[i]!;
          bar.style.transform = `scaleY(${0.06 + 0.94 * value})`;
        });
      },
      reduced ? REDUCED_MOTION_STEP_MS : STEP_MS,
    );
    return () => clearInterval(timer);
  }, [level]);

  return (
    <div ref={container} aria-hidden className="flex h-12 items-center justify-center gap-1">
      {Array.from({ length: BARS }, (_, i) => (
        <span
          key={i}
          className="h-full w-1 rounded-full bg-red-500 transition-transform duration-75 motion-reduce:transition-none"
          style={{ transform: "scaleY(0.06)" }}
        />
      ))}
    </div>
  );
}
