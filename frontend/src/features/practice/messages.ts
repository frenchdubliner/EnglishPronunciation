import { ApiError } from "@/lib/api-client";

const GRADING: Record<string, string> = {
  invalid_audio: "The recording could not be read. Please record it again.",
  too_short: "That was too short to grade. Press record, wait a moment, then read the whole sentence.",
  no_speech:
    "We could not hear any speech. Check that the right microphone is selected and not muted.",
  clipped: "The recording is distorted. Move away from the microphone or lower its volume.",
  grading_unavailable: "This server is not set up to grade recordings. Tell its administrator.",
  internal_error: "Something went wrong while grading. This is not your fault; please try again.",
};

/** For AttemptRead.error_code. */
export const gradingMessage = (code: string | null): string =>
  GRADING[code ?? ""] ?? "This recording could not be graded. Please try again.";

const MICROPHONE: Record<string, string> = {
  NotAllowedError:
    "The microphone is blocked. Allow it for this site in your browser's address bar, then try again.",
  NotFoundError: "No microphone was found. Connect one, then try again.",
  NotReadableError:
    "The microphone is not sending any sound. Check that it is connected and that no other app is using it.",
  SecurityError:
    "Recording needs a secure page. Open this site with https:// (or on localhost) in an up-to-date browser.",
};

/** For errors from Recorder, which uses the browser's own error names. */
export const microphoneMessage = (error: unknown): string =>
  MICROPHONE[error instanceof Error ? error.name : ""] ??
  "The recording could not be made. Please try again.";

export function requestMessage(error: unknown): string {
  if (!(error instanceof ApiError)) {
    return "The server could not be reached. Check your connection and try again.";
  }
  switch (error.status) {
    case 401:
      return "Your session has ended. Log in again to continue.";
    case 404:
      return "This exercise is no longer available. Try the next one.";
    case 413:
      return "The recording is too long. Please make a shorter one.";
    case 501:
      return "Practice is not available on this server yet.";
    default:
      return "The server had a problem. Please try again in a moment.";
  }
}
