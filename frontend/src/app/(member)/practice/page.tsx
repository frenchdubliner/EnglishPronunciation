"use client";

import { useCallback, useEffect, useState } from "react";
import type { Progress, SrsQueue } from "@/contracts";
import { referenceAudioUrl } from "@/features/content";
import { createPlayer } from "@/features/playback";
import { PracticeArena } from "@/features/practice";
import { getProgress } from "@/features/progress";
import { createRecorder } from "@/features/recorder";
import { getSrsQueue } from "@/features/srs";
import { ApiError } from "@/lib/api-client";

type QueueState =
  | { name: "loading" }
  | { name: "failed"; message: string }
  | { name: "loaded"; queue: SrsQueue };

export default function PracticePage() {
  const [state, setState] = useState<QueueState>({ name: "loading" });
  const [progress, setProgress] = useState<Progress | null>(null);
  const [round, setRound] = useState(0);

  useEffect(() => {
    let active = true;
    getSrsQueue().then(
      (queue) => active && setState({ name: "loaded", queue }),
      (error: unknown) => active && setState({ name: "failed", message: messageFor(error) }),
    );
    return () => {
      active = false;
    };
  }, [round]);

  const refreshProgress = useCallback(() => {
    getProgress().then(
      // XP never goes down, so a lower total is an older answer that arrived late.
      (next) => setProgress((old) => (old && old.xp_total > next.xp_total ? old : next)),
      () => {}, // practising works without the XP bar
    );
  }, []);
  useEffect(refreshProgress, [refreshProgress]);

  const reload = () => {
    setState({ name: "loading" });
    setRound(round + 1);
  };

  if (state.name === "loading") return <p role="status">Loading your exercises…</p>;
  if (state.name === "failed") {
    return (
      <Notice title="Practice could not be loaded" action="Try again" onAction={reload} alert>
        {state.message}
      </Notice>
    );
  }
  if (state.queue.items.length === 0) {
    const next = state.queue.next_review_date;
    return (
      <Notice title="Nothing to practise right now" action="Check again" onAction={reload}>
        {next
          ? `Your next review is on ${new Date(next).toLocaleString("en-GB", { dateStyle: "long", timeStyle: "short" })}.`
          : "There are no exercises for your accent and level yet."}
      </Notice>
    );
  }
  return (
    <PracticeArena
      key={round}
      items={state.queue.items}
      progress={progress}
      createRecorder={createRecorder}
      createPlayer={createPlayer}
      referenceAudioUrl={referenceAudioUrl}
      onGraded={refreshProgress}
      onFinished={reload}
    />
  );
}

function messageFor(error: unknown): string {
  if (!(error instanceof ApiError)) {
    return "The server could not be reached. Check your connection and try again.";
  }
  if (error.status === 501) return "Practice is not available on this server yet.";
  if (error.status === 401) return "Your session has ended. Log in again to continue.";
  return "The server had a problem. Please try again in a moment.";
}

interface NoticeProps {
  title: string;
  action: string;
  onAction: () => void;
  alert?: boolean;
  children: string;
}

function Notice({ title, action, onAction, alert, children }: NoticeProps) {
  return (
    <div role={alert ? "alert" : undefined} className="flex flex-col items-start gap-3">
      <h1 className="text-2xl font-semibold">{title}</h1>
      <p>{children}</p>
      <button
        type="button"
        onClick={onAction}
        className="rounded-full bg-indigo-700 px-5 py-2.5 font-semibold text-white hover:bg-indigo-800"
      >
        {action}
      </button>
    </div>
  );
}
