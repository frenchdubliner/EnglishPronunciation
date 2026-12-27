"use client";

import Link from "next/link";
import { useMemo, type ReactNode } from "react";
import type { DayActivity, Phoneme, Progress, SoundProgress } from "@/contracts";
import { BAND_LABEL, BAND_STYLE, formatScore, type Band } from "@/lib/score";
import { ActivityChart } from "./activity-chart";
import { groupSounds, type SoundTile } from "./sounds";

export interface ProgressOverviewProps {
  progress: Progress;
  /** Oldest first, ending today. */
  activity: DayActivity[];
  /** Every sound of the learner's accent. */
  phonemes: Phoneme[];
  /** The practised ones, in the order to show them. */
  sounds: SoundProgress[];
}

const BAND_RANGE: Record<Band, string> = {
  poor: "below 70",
  close: "70 to 80",
  good: "above 80",
};

export function ProgressOverview({ progress, activity, phonemes, sounds }: ProgressOverviewProps) {
  const { practised, untried } = useMemo(() => groupSounds(phonemes, sounds), [phonemes, sounds]);
  // A few rare sounds are graded but not on the list; they must not change the total.
  const tried = phonemes.length - untried.length;
  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-semibold">Your progress</h1>
        <Link
          href="/practice"
          className="rounded-full bg-indigo-700 px-5 py-2.5 font-semibold text-white hover:bg-indigo-800"
        >
          Practise now
        </Link>
      </div>

      <div className="grid gap-4 sm:grid-cols-3">
        <Level progress={progress} />
        <Card title="Streak">
          <Figure value={progress.streak_days} unit={progress.streak_days === 1 ? "day" : "days"} />
          <p className="mt-1 text-sm text-slate-600">{streakNote(progress, activity)}</p>
        </Card>
        <Card title="Sounds practised">
          <Figure value={tried} unit={`of ${phonemes.length}`} />
          <p className="mt-1 text-sm text-slate-600">{practised.good.length} clear</p>
        </Card>
      </div>

      <Card title={`Recordings per day, last ${activity.length} days`}>
        <ActivityChart days={activity} />
      </Card>

      <Card title="Your sounds">
        {sounds.length === 0 ? (
          <p className="text-slate-700">Record your first sentence to see how you say each sound.</p>
        ) : (
          <>
            <p className="text-sm text-slate-600">
              Average of your last 5 recordings of each sound. Scores are automatic estimates and can
              be wrong.
            </p>
            {(["poor", "close", "good"] as const).map(
              (band) =>
                practised[band].length > 0 && (
                  <SoundGroup key={band} band={band} tiles={practised[band]} />
                ),
            )}
          </>
        )}
        {untried.length > 0 && (
          <section className="mt-5">
            <h3 className="font-semibold">
              Not practised yet <Count n={untried.length} />
            </h3>
            <ul className="mt-2 flex flex-wrap gap-2 text-sm">
              {untried.map((p) => (
                <li key={p.symbol} className="rounded-lg bg-slate-100 px-2.5 py-1.5">
                  <span className="font-semibold">/{p.symbol}/</span>{" "}
                  <span className="text-slate-600">{p.example_word}</span>
                </li>
              ))}
            </ul>
          </section>
        )}
      </Card>
    </div>
  );
}

function streakNote({ streak_days }: Progress, activity: DayActivity[]): string {
  if (activity.at(-1)?.attempts) return "You have practised today";
  return streak_days > 0 ? "Practise today to keep it" : "Practise today to start one";
}

function Level({ progress }: { progress: Progress }) {
  const { level, xp_into_level, xp_for_next_level, xp_total } = progress;
  return (
    <Card title="Level">
      <Figure value={level} unit={`${xp_total} XP in total`} />
      <div
        role="progressbar"
        aria-label={`Progress to level ${level + 1}`}
        aria-valuemin={0}
        aria-valuemax={xp_for_next_level}
        aria-valuenow={xp_into_level}
        aria-valuetext={`${xp_into_level} of ${xp_for_next_level} XP`}
        className="mt-2 h-2 overflow-hidden rounded-full bg-slate-200"
      >
        <div
          className="h-full rounded-full bg-indigo-600"
          style={{ width: `${(100 * xp_into_level) / xp_for_next_level}%` }}
        />
      </div>
      <p className="mt-1 text-sm text-slate-600">
        {xp_for_next_level - xp_into_level} XP to level {level + 1}
      </p>
    </Card>
  );
}

function SoundGroup({ band, tiles }: { band: Band; tiles: SoundTile[] }) {
  return (
    <section className="mt-5">
      <h3 className="font-semibold">
        <span className={`rounded px-1.5 py-0.5 ${BAND_STYLE[band]}`}>{BAND_LABEL[band]}</span>{" "}
        <span className="text-sm font-normal text-slate-600">{BAND_RANGE[band]}</span>{" "}
        <Count n={tiles.length} />
      </h3>
      <ul className="mt-2 grid grid-cols-2 gap-2 sm:grid-cols-4">
        {tiles.map(({ symbol, example, sound, change }) => (
          <li key={symbol} className="rounded-lg border border-slate-200 p-2.5">
            <p className="flex items-baseline justify-between gap-2">
              <span className="text-lg font-semibold">/{symbol}/</span>
              <span className="font-semibold tabular-nums">{formatScore(sound.recent_score)}</span>
            </p>
            <p className="flex items-baseline justify-between gap-2 text-sm text-slate-600">
              <span>{example}</span>
              {change !== null && (
                <span className="shrink-0">
                  <span aria-hidden>{change > 0 ? "▲" : "▼"} </span>
                  <span className="sr-only">{change > 0 ? "up" : "down"} </span>
                  {Math.abs(change)}
                </span>
              )}
            </p>
          </li>
        ))}
      </ul>
    </section>
  );
}

function Card({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      <h2 className="mb-2 font-semibold text-slate-700">{title}</h2>
      {children}
    </section>
  );
}

const Figure = ({ value, unit }: { value: number; unit: string }) => (
  <p>
    <span className="text-4xl font-bold">{value}</span>{" "}
    <span className="text-slate-600">{unit}</span>
  </p>
);

const Count = ({ n }: { n: number }) => (
  <span className="text-sm font-normal text-slate-600">({n})</span>
);
