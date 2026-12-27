import createClient from "openapi-fetch";
import type { paths } from "@/contracts/api.gen";

/** For Client Components: requests are same-origin and proxied by next.config.ts. */
export const api = createClient<paths>({ baseUrl: "/" });

export class ApiError extends Error {
  constructor(
    readonly status: number,
    readonly code: string,
    message: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

/** Return the response data, or throw ApiError. */
export async function unwrap<T>(
  request: Promise<{ data?: T; error?: unknown; response: Response }>,
): Promise<T> {
  const { data, error, response } = await request;
  if (response.ok) return data as T;

  const body = (typeof error === "object" && error !== null ? error : {}) as Record<string, unknown>;
  // FastAPI's own 422 responses have `detail` instead of `code` and `message`.
  const fallback = response.status === 422 ? "validation_error" : "unknown_error";
  throw new ApiError(
    response.status,
    typeof body.code === "string" ? body.code : fallback,
    typeof body.message === "string" ? body.message : `Request failed (${response.status})`,
  );
}
