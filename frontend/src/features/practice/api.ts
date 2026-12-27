import { api, unwrap } from "@/lib/api-client";

/** Returns a pending attempt; poll getAttempt until its status changes. */
export const submitAttempt = (exerciseId: string, wav: Blob) =>
  unwrap(
    api.POST("/api/v1/attempts", {
      body: { exercise_id: exerciseId, audio: "" }, // typed placeholder, replaced below
      bodySerializer: () => {
        const form = new FormData();
        form.append("exercise_id", exerciseId);
        form.append("audio", wav, "attempt.wav");
        return form;
      },
    }),
  );

export const getAttempt = (attempt_id: string) =>
  unwrap(api.GET("/api/v1/attempts/{attempt_id}", { params: { path: { attempt_id } } }));

export const listAttempts = (query: { exercise_id?: string; limit?: number; offset?: number }) =>
  unwrap(api.GET("/api/v1/attempts", { params: { query } }));

/** Deletes every attempt, sound score, review and XP of the user, in every accent. */
export const resetProgress = () => unwrap(api.DELETE("/api/v1/attempts"));
