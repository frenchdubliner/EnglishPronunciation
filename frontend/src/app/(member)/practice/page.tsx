"use client";

import { PracticeSession } from "@/features/practice";
import { createRecorder } from "@/features/recorder";

export default function PracticePage() {
  // TODO: fill exerciseIds from getSrsQueue() in features/srs.
  return <PracticeSession exerciseIds={[]} createRecorder={createRecorder} />;
}
