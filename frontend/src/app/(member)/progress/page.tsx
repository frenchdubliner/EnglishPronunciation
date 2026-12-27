"use client";

import { useEffect, useState } from "react";
import { getMe } from "@/features/auth";
import { listPhonemes } from "@/features/content";
import {
  getActivity,
  getProgress,
  ProgressOverview,
  type ProgressOverviewProps,
} from "@/features/progress";
import { getSounds } from "@/features/srs";

const ACTIVITY_DAYS = 14;

async function load(): Promise<ProgressOverviewProps> {
  const [progress, activity, sounds, phonemes] = await Promise.all([
    getProgress(),
    getActivity(ACTIVITY_DAYS),
    getSounds(),
    getMe().then((user) => listPhonemes(user.target_accent)),
  ]);
  return { progress, activity, sounds, phonemes };
}

export default function ProgressPage() {
  const [data, setData] = useState<ProgressOverviewProps | "failed" | null>(null);

  useEffect(() => {
    let active = true;
    load().then(
      (loaded) => active && setData(loaded),
      () => active && setData("failed"),
    );
    return () => {
      active = false;
    };
  }, []);

  if (data === null) return <p role="status">Loading your progress…</p>;
  if (data === "failed") {
    return <p role="alert">Your progress could not be loaded. Reload the page to try again.</p>;
  }
  return <ProgressOverview {...data} />;
}
