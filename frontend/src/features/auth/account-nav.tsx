"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { ApiError } from "@/lib/api-client";
import { getMe, logout } from "./api";

/** "Log in", or "Settings" and "Log out", whichever applies. Nothing until the server has answered. */
export function AccountNav() {
  const pathname = usePathname();
  const [loggedIn, setLoggedIn] = useState<boolean | null>(null);
  const [leaving, setLeaving] = useState<"no" | "busy" | "failed">("no");

  // Logging in and an expired session both lead to another page, so check again on each one.
  useEffect(() => {
    let active = true;
    getMe().then(
      () => active && setLoggedIn(true),
      (error: unknown) => {
        if (active && error instanceof ApiError && error.status === 401) setLoggedIn(false);
      },
    );
    return () => {
      active = false;
    };
  }, [pathname]);

  async function leave() {
    setLeaving("busy");
    try {
      await logout();
    } catch {
      return setLeaving("failed");
    }
    // A full page load, so nothing of this user stays in memory.
    // eslint-disable-next-line @next/next/no-location-assign-relative-destination
    window.location.assign("/login");
  }

  if (loggedIn === null) return null;
  if (!loggedIn) return <Link href="/login">Log in</Link>;
  return (
    <>
      {leaving === "failed" && (
        <span role="alert" className="text-red-800">
          Could not log out. Try again.
        </span>
      )}
      <Link href="/settings">Settings</Link>
      <button
        type="button"
        disabled={leaving === "busy"}
        onClick={() => void leave()}
        className="cursor-pointer"
      >
        Log out
      </button>
    </>
  );
}
