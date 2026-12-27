"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";
import { ApiError } from "@/lib/api-client";
import { getMe } from "./api";

/**
 * Shows its children to logged-in users and sends everyone else to the login page.
 * This is for navigation only; the API is what protects the data.
 */
export function RequireUser({ children }: { children: ReactNode }) {
  const router = useRouter();
  const [state, setState] = useState<"checking" | "allowed" | "failed">("checking");

  useEffect(() => {
    let active = true;
    getMe().then(
      () => {
        if (active) setState("allowed");
      },
      (error: unknown) => {
        if (!active) return;
        if (error instanceof ApiError && error.status === 401) router.replace("/login");
        else setState("failed");
      },
    );
    return () => {
      active = false;
    };
  }, [router]);

  if (state === "failed") {
    return <p role="alert">The server could not be reached. Reload the page to try again.</p>;
  }
  return state === "allowed" ? children : <p>Loading…</p>;
}
