import { api, unwrap } from "@/lib/api-client";

export const getProgress = () => unwrap(api.GET("/api/v1/progress"));

/** One entry per day up to today, oldest first. */
export const getActivity = (days: number) =>
  unwrap(api.GET("/api/v1/progress/activity", { params: { query: { days } } }));
