import type { Recorder } from "@/contracts";

export interface PracticeSessionProps {
  exerciseIds: string[];
  /** Injected by the page, so this feature does not depend on features/recorder. */
  createRecorder: () => Recorder;
}

export function PracticeSession({ exerciseIds }: PracticeSessionProps) {
  return <p>TODO: record, submit and show scores for {exerciseIds.length} exercises.</p>;
}
