"use client";

import { useEffect, useEffectEvent, useState } from "react";
import type {
  Accent,
  Attempt,
  Exercise,
  PhonemeScore,
  Player,
  Progress,
  Recorder,
  SrsQueue,
} from "@/contracts";
import { BAND_LABEL, BAND_STYLE, bandOf, formatScore, type Band } from "@/lib/score";
import type { AttemptState } from "./attempt";
import { correctWord, learnerWord } from "./clips";
import { hintFor } from "./hints";
import { LevelMeter } from "./level-meter";
import { PlayButton } from "./play-button";
import { ScoredSentence } from "./scored-sentence";
import { playLevelUp, playPass, prepareSounds, useMuted } from "./sounds";
import { useAttempt } from "./use-attempt";
import { usePlayback } from "./use-playback";
import { weakestSounds } from "./weakest-sounds";
import { XpBar } from "./xp-bar";

export interface PracticeArenaProps {
  /** Exercises in practice order, at least one. */
  items: SrsQueue["items"];
  /** Null while unknown; the XP bar is then hidden. */
  progress: Progress | null;
  /** Injected by the page, so this feature does not depend on features/recorder. */
  createRecorder: () => Recorder;
  /** Injected for the same reason. */
  createPlayer: () => Player;
  /** Where the correct recording of an exercise is, for those that have one. */
  referenceAudioUrl: (exerciseId: string) => string;
  /** An attempt was graded and its XP saved: time to load the new progress. */
  onGraded: (attempt: Attempt) => void;
  /** The learner has gone past the last exercise. */
  onFinished: () => void;
}

const ACCENT_NAME: Record<Accent, string> = {
  "en-GB-RP": "British (RP)",
  "en-US-GA": "American (GA)",
};

const SLOW = 0.7;

const BUTTON =
  "rounded-full px-6 py-3 text-lg font-semibold transition focus-visible:outline-3 focus-visible:outline-offset-2 focus-visible:outline-indigo-600 motion-reduce:transition-none";
const SECONDARY = `${BUTTON} border border-slate-400 text-slate-800 hover:bg-slate-100`;

export function PracticeArena({
  items,
  progress,
  createRecorder,
  createPlayer,
  referenceAudioUrl,
  onGraded,
  onFinished,
}: PracticeArenaProps) {
  const [index, setIndex] = useState(0);
  const [muted, setMuted] = useMuted();
  const item = items[index];
  if (!item) return null;

  const isLast = index === items.length - 1;
  return (
    <section aria-label="Pronunciation practice" className="flex flex-col gap-6">
      <h1 className="sr-only">Practice</h1>
      <div className="flex items-center gap-4">
        {progress ? <XpBar progress={progress} /> : <div className="flex-1" />}
        <button
          type="button"
          aria-pressed={muted}
          onClick={() => setMuted(!muted)}
          className="shrink-0 rounded-full border border-slate-300 px-3 py-2 text-sm font-medium hover:bg-slate-100 focus-visible:outline-3 focus-visible:outline-indigo-600 aria-pressed:bg-slate-200"
        >
          Mute sounds
        </button>
      </div>
      <ExerciseCard
        key={`${index}:${item.exercise.id}`}
        exercise={item.exercise}
        targets={item.target_phonemes}
        position={`${index + 1} of ${items.length}`}
        createRecorder={createRecorder}
        createPlayer={createPlayer}
        referenceUrl={
          item.exercise.has_reference_audio ? referenceAudioUrl(item.exercise.id) : null
        }
        onGraded={onGraded}
        onNext={() => (isLast ? onFinished() : setIndex(index + 1))}
      />
    </section>
  );
}

interface ExerciseCardProps {
  exercise: Exercise;
  targets: string[];
  position: string;
  createRecorder: () => Recorder;
  createPlayer: () => Player;
  referenceUrl: string | null;
  onGraded: (attempt: Attempt) => void;
  onNext: () => void;
}

function ExerciseCard(props: ExerciseCardProps) {
  const { exercise, targets, position, createRecorder, createPlayer, referenceUrl, onNext } = props;
  const { state, flow } = useAttempt(exercise.id, createRecorder);
  const playback = usePlayback(createPlayer);

  const celebrate = useEffectEvent((attempt: Attempt) => {
    props.onGraded(attempt);
    const passed = attempt.result !== null && bandOf(attempt.result.overall) === "good";
    if (passed) playPass();
    if (attempt.new_level !== null) playLevelUp(passed ? 0.6 : 0);
  });
  useEffect(() => {
    if (state.name === "graded") celebrate(state.attempt);
  }, [state]);

  const attempt = state.name === "graded" ? state.attempt : null;
  const recording = state.name === "graded" ? state.recording : null;
  // The microphone would pick up the speakers.
  const canListen = ["ready", "graded", "failed"].includes(state.name);

  function listenToWord(index: number) {
    const word = exercise.words[index]?.text;
    const correct = referenceUrl && correctWord(exercise, referenceUrl, index);
    const yours =
      attempt && recording && learnerWord(exercise, attempt.result!.phonemes, recording, index);
    if (!correct && !yours) return null;
    return (
      <div className="mt-4 flex flex-wrap items-center gap-2">
        <span className="w-full text-sm text-slate-600">Hear “{word}”</span>
        {correct && (
          <PlayButton
            id={`correct:${index}`}
            clip={correct}
            playback={playback}
            label="Correct"
            description={`Correct “${word}”`}
          />
        )}
        {yours && (
          <PlayButton
            id={`you:${index}`}
            clip={yours}
            playback={playback}
            label="You"
            description={`You saying “${word}”`}
          />
        )}
        {playback.failed && <PlaybackError />}
      </div>
    );
  }
  const canCancel = state.name === "starting" || state.name === "recording";
  return (
    <article className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm sm:p-8">
      <header className="mb-4 flex flex-wrap justify-between gap-x-4 gap-y-1 text-sm text-slate-600">
        <span>
          {ACCENT_NAME[exercise.accent]}
          {targets.length > 0 && ` · Focus on ${targets.map((t) => `/${t}/`).join(" ")}`}
        </span>
        <span>{position}</span>
      </header>

      <ScoredSentence
        exercise={exercise}
        scores={attempt?.result?.phonemes ?? null}
        listen={listenToWord}
      />

      {canListen && (referenceUrl || recording) && (
        <div className="mt-4 flex flex-wrap items-center gap-2">
          {referenceUrl && (
            <>
              <PlayButton
                id="correct"
                clip={{ source: referenceUrl }}
                playback={playback}
                label="Listen"
                description="Listen to the correct pronunciation"
              />
              <PlayButton
                id="slow"
                clip={{ source: referenceUrl, speed: SLOW }}
                playback={playback}
                label="Slowly"
                description="Slowly: listen to the correct pronunciation"
              />
            </>
          )}
          {recording && (
            <PlayButton
              id="you"
              clip={{ source: recording }}
              playback={playback}
              label="Your recording"
            />
          )}
          {playback.failed && <PlaybackError />}
        </div>
      )}

      <div className="mt-6 flex min-h-12 flex-col justify-center">
        {state.name === "recording" && <LevelMeter level={flow.level} />}
        {/* Always present, so screen readers announce each change. */}
        <p role="status" className={attempt ? "sr-only" : "text-center text-slate-700"}>
          {state.name === "ready" && referenceUrl
            ? "Listen first, then press record and read the sentence aloud."
            : statusText(state)}
        </p>
        {state.name === "failed" && (
          <p role="alert" className="rounded-lg bg-red-50 p-3 text-center text-red-900">
            {state.message}
          </p>
        )}
        {attempt && <Summary attempt={attempt} />}
      </div>

      <div className="mt-6 flex flex-wrap items-center justify-center gap-3">
        <MainButton
          state={state}
          onRecord={() => {
            playback.stop();
            prepareSounds();
            void flow.record();
          }}
          onStop={() => void flow.stop()}
        />
        {state.name === "failed" && state.retry && (
          <button type="button" className={SECONDARY} onClick={() => void flow.retry()}>
            {state.retry === "send" ? "Send again" : "Check again"}
          </button>
        )}
        {canCancel ? (
          <button type="button" className={SECONDARY} onClick={flow.reset}>
            Cancel
          </button>
        ) : (
          <button type="button" className={SECONDARY} onClick={onNext}>
            {attempt ? "Next" : "Skip"}
          </button>
        )}
      </div>

      {attempt && <Advice scores={attempt.result!.phonemes} accent={exercise.accent} />}
    </article>
  );
}

function PlaybackError() {
  return (
    <p role="alert" className="text-sm text-red-800">
      The sound could not be played.
    </p>
  );
}

function statusText(state: AttemptState): string {
  switch (state.name) {
    case "ready":
      return "Press record and read the sentence aloud.";
    case "starting":
      return "Waiting for the microphone…";
    case "recording":
      return "Recording. Press stop when you have finished.";
    case "sending":
      return "Sending your recording…";
    case "grading":
      return "Listening to your pronunciation…";
    case "graded":
      return spokenResult(state.attempt); // also shown by Summary
    case "failed":
      return ""; // the error announces itself
  }
}

function spokenResult({ result, xp_awarded, new_level }: Attempt): string {
  const overall = result!.overall;
  const parts = [`Score: ${formatScore(overall)} out of 100. ${VERDICT[bandOf(overall)]}.`];
  if (xp_awarded) parts.push(`${xp_awarded} XP earned.`);
  if (new_level !== null) parts.push(`You reached level ${new_level}.`);
  return parts.join(" ");
}

/** One button for the whole cycle, so keyboard focus stays where it is. */
function MainButton({
  state,
  onRecord,
  onStop,
}: {
  state: AttemptState;
  onRecord: () => void;
  onStop: () => void;
}) {
  const recording = state.name === "recording";
  const busy = ["starting", "sending", "grading"].includes(state.name);
  const label = {
    ready: "Record",
    starting: "Starting…",
    recording: "Stop",
    sending: "Checking…",
    grading: "Checking…",
    graded: "Record again",
    failed: "Record again",
  }[state.name];
  return (
    <button
      type="button"
      aria-disabled={busy} // `disabled` would lose the focus
      onClick={busy ? undefined : recording ? onStop : onRecord}
      className={`${BUTTON} min-w-44 text-white ${
        busy
          ? "cursor-wait bg-slate-500"
          : recording
            ? "bg-red-700 hover:bg-red-800"
            : "bg-indigo-700 hover:bg-indigo-800"
      }`}
    >
      <span
        aria-hidden
        className={`mr-2 inline-block size-3 bg-current ${recording ? "" : "rounded-full"} ${busy ? "animate-pulse motion-reduce:animate-none" : ""}`}
      />
      {label}
    </button>
  );
}

const VERDICT: Record<Band, string> = {
  good: "Sentence passed",
  close: "Nearly there",
  poor: "Keep practising",
};

function Summary({ attempt }: { attempt: Attempt }) {
  const { overall, prosody } = attempt.result!;
  return (
    <div className="flex flex-wrap items-center justify-center gap-x-6 gap-y-3">
      <p>
        <span className="text-5xl font-bold tabular-nums">{formatScore(overall)}</span>
        <span className="text-slate-600"> / 100</span>
      </p>
      <div>
        <p className="text-lg font-semibold">{VERDICT[bandOf(overall)]}</p>
        <p className="text-slate-700">
          {attempt.xp_awarded ? `+${attempt.xp_awarded} XP` : "No XP this time"}
          {prosody !== null && ` · Rhythm ${formatScore(prosody)}`}
        </p>
      </div>
      {attempt.new_level !== null && (
        <p className="rounded-full bg-indigo-700 px-4 py-2 font-semibold text-white">
          Level up! You reached level {attempt.new_level}
        </p>
      )}
    </div>
  );
}

const BAND_RANGE: Record<Band, string> = {
  good: "above 80",
  close: "70 to 80",
  poor: "below 70",
};

/** What the colours mean and which sounds to practise. */
function Advice({ scores, accent }: { scores: PhonemeScore[]; accent: Accent }) {
  const weakest = weakestSounds(scores, 3);
  return (
    <div className="mt-8 flex flex-col gap-5 border-t border-slate-200 pt-6">
      <ul className="flex flex-wrap justify-center gap-x-5 gap-y-3 text-sm">
        {(["good", "close", "poor"] as const).map((band) => (
          <li key={band}>
            <span
              className={`rounded px-1.5 py-1 font-semibold underline decoration-2 underline-offset-4 ${BAND_STYLE[band]}`}
            >
              {BAND_LABEL[band]}
            </span>{" "}
            {BAND_RANGE[band]}
          </li>
        ))}
      </ul>
      <p className="text-center text-sm text-slate-600">
        Select coloured letters for details. Scores are automatic estimates and can be wrong.
      </p>
      {weakest.length > 0 && (
        <div>
          <h2 className="font-semibold">Work on these next</h2>
          <ul className="mt-2 flex flex-col gap-2">
            {weakest.map((score) => (
              <li key={score.expected} className="rounded-lg bg-slate-50 p-3">
                <span className="font-semibold">/{score.expected}/</span>{" "}
                {hintFor(score.expected, accent)?.tip}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
