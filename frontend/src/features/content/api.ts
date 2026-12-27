import type { Accent, ExerciseKind } from "@/contracts";
import { api, unwrap } from "@/lib/api-client";

export interface ExerciseFilter {
  accent: Accent;
  kind?: ExerciseKind;
  level?: number;
  limit?: number;
  offset?: number;
}

export const listPhonemes = (accent: Accent) =>
  unwrap(api.GET("/api/v1/phonemes", { params: { query: { accent } } }));

export const listExercises = (query: ExerciseFilter) =>
  unwrap(api.GET("/api/v1/exercises", { params: { query } }));

export const getExercise = (exercise_id: string) =>
  unwrap(api.GET("/api/v1/exercises/{exercise_id}", { params: { path: { exercise_id } } }));

/** Use as an <audio> src when `has_reference_audio` is true. */
export const referenceAudioUrl = (exerciseId: string) =>
  `/api/v1/exercises/${encodeURIComponent(exerciseId)}/reference-audio`;
