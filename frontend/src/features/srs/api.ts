import type { Accent } from "@/contracts";
import { api, unwrap } from "@/lib/api-client";

/** Omit `accent` to use the user's target accent. */
export const getSrsQueue = (query: { accent?: Accent; limit?: number } = {}) =>
  unwrap(api.GET("/api/v1/srs/queue", { params: { query } }));

/** Every sound practised so far in the user's accent, lowest recent score first. */
export const getSounds = () => unwrap(api.GET("/api/v1/srs/sounds"));
