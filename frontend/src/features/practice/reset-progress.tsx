"use client";

import { useState } from "react";
import { resetProgress } from "./api";

/** Deletes all progress, after a confirmation. */
export function ResetProgress() {
  const [state, setState] = useState<"idle" | "confirming" | "busy" | "failed" | "done">("idle");

  async function reset() {
    setState("busy");
    try {
      await resetProgress();
      setState("done");
    } catch {
      setState("failed");
    }
  }

  if (state === "done") {
    return <p role="status">Your progress was reset. You are back at level 1.</p>;
  }
  if (state === "idle") {
    return (
      <button
        type="button"
        onClick={() => setState("confirming")}
        className="self-start rounded border border-red-700 px-4 py-2 text-red-700"
      >
        Reset my progress
      </button>
    );
  }
  return (
    <div
      role="group"
      aria-labelledby="reset-question"
      className="flex flex-col gap-3 rounded border border-red-700 p-4"
    >
      <p id="reset-question" className="font-semibold">
        Delete all your progress? This cannot be undone.
      </p>
      {state === "failed" && (
        <p role="alert" className="text-red-700">
          Your progress could not be reset. Please try again.
        </p>
      )}
      <div className="flex flex-wrap gap-3">
        <button
          type="button"
          autoFocus
          disabled={state === "busy"}
          onClick={() => setState("idle")}
          className="rounded border px-4 py-2 disabled:opacity-50"
        >
          Cancel
        </button>
        <button
          type="button"
          disabled={state === "busy"}
          onClick={() => void reset()}
          className="rounded bg-red-700 px-4 py-2 text-white disabled:opacity-50"
        >
          Yes, delete my progress
        </button>
      </div>
    </div>
  );
}
