import { api, unwrap } from "@/lib/api-client";

export const getProgress = () => unwrap(api.GET("/api/v1/progress"));
