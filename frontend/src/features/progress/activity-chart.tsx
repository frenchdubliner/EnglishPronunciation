import { useState } from "react";
import type { DayActivity } from "@/contracts";

/** Days are UTC dates, so they must not be shifted to the reader's time zone. */
const format = (day: string, options: Intl.DateTimeFormatOptions) =>
  new Date(`${day}T00:00:00Z`).toLocaleDateString("en-GB", { ...options, timeZone: "UTC" });
const longDay = (day: string) => format(day, { weekday: "short", day: "numeric", month: "short" });
const recordings = (n: number) => `${n} ${n === 1 ? "recording" : "recordings"}`;

/** Recordings per day. */
export function ActivityChart({ days }: { days: DayActivity[] }) {
  const [active, setActive] = useState<number | null>(null);
  const most = Math.max(...days.map((d) => d.attempts));
  if (most === 0) {
    return <p className="text-slate-700">No recordings in the last {days.length} days.</p>;
  }
  const best = days.findLastIndex((d) => d.attempts === most);
  const shown = active === null ? undefined : days[active];

  return (
    <div>
      {/* The table below has the same data for keyboards and screen readers. */}
      <div aria-hidden className="relative pt-6" onPointerLeave={() => setActive(null)}>
        <div className="flex h-32 border-b border-slate-300">
          {days.map(({ day, attempts }, i) => (
            <div
              key={day}
              onPointerEnter={() => setActive(i)}
              onPointerDown={() => setActive(i)}
              className="relative flex h-full flex-1 items-end justify-center px-px"
            >
              {attempts > 0 && (
                <div
                  className={`relative w-full max-w-6 rounded-t ${active === i ? "bg-indigo-800" : "bg-indigo-600"}`}
                  style={{ height: `${(100 * attempts) / most}%`, minHeight: 4 }}
                >
                  {i === best && active === null && (
                    <span className="absolute -top-6 left-1/2 -translate-x-1/2 text-sm font-semibold text-slate-800 tabular-nums">
                      {attempts}
                    </span>
                  )}
                </div>
              )}
            </div>
          ))}
        </div>
        <div className="mt-1 flex text-xs text-slate-600">
          {days.map(({ day }, i) => (
            <span key={day} className="flex-1 text-center">
              {i === days.length - 1 ? "Today" : (days.length - 1 - i) % 2 === 0 && Number(day.slice(8))}
            </span>
          ))}
        </div>
        {shown && active !== null && (
          <div
            className="pointer-events-none absolute -top-8 z-10 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm whitespace-nowrap shadow-lg"
            style={{
              left: `${(100 * (active + 0.5)) / days.length}%`,
              transform: `translateX(-${(100 * active) / (days.length - 1)}%)`, // stays inside
            }}
          >
            <span className="font-semibold">{recordings(shown.attempts)}</span>
            <span className="text-slate-600">
              {" "}
              · {shown.xp} XP · {longDay(shown.day)}
            </span>
          </div>
        )}
      </div>
      <details className="mt-3 text-sm">
        <summary className="cursor-pointer text-slate-700">Show as a table</summary>
        <table className="mt-2 w-full max-w-sm text-left tabular-nums">
          <thead className="text-slate-600">
            <tr>
              <th className="py-1 font-medium">Day</th>
              <th className="py-1 text-right font-medium">Recordings</th>
              <th className="py-1 text-right font-medium">XP</th>
            </tr>
          </thead>
          <tbody>
            {days.toReversed().map((d) => (
              <tr key={d.day} className="border-t border-slate-200">
                <td className="py-1">{longDay(d.day)}</td>
                <td className="py-1 text-right">{d.attempts}</td>
                <td className="py-1 text-right">{d.xp}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </div>
  );
}
