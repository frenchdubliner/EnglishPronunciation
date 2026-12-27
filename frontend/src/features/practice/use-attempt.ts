import { useEffect, useState, useSyncExternalStore } from "react";
import type { Recorder } from "@/contracts";
import { getAttempt, submitAttempt } from "./api";
import { AttemptFlow, type AttemptState } from "./attempt";

const READY: AttemptState = { name: "ready" };

/** Record and grade one exercise. Use a new component `key` for each exercise. */
export function useAttempt(exerciseId: string, createRecorder: () => Recorder) {
  const [flow] = useState(
    () =>
      new AttemptFlow({
        createRecorder,
        submit: (wav) => submitAttempt(exerciseId, wav),
        get: getAttempt,
      }),
  );
  const state = useSyncExternalStore(flow.subscribe, flow.getState, () => READY);
  useEffect(() => flow.reset, [flow]); // on unmount: release the microphone, stop polling
  return { state, flow };
}
