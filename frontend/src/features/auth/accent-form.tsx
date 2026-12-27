"use client";

import { useEffect, useState } from "react";
import type { Accent } from "@/contracts";
import { AccentSelect } from "./accent-select";
import { getMe, setTargetAccent } from "./api";
import { Form } from "./form";

/** Changes the accent the logged-in user practises. */
export function AccentForm() {
  const [accent, setAccent] = useState<Accent | "failed" | null>(null);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    let active = true;
    getMe().then(
      (user) => active && setAccent(user.target_accent),
      () => active && setAccent("failed"),
    );
    return () => {
      active = false;
    };
  }, []);

  async function save(data: FormData) {
    setSaved(false);
    await setTargetAccent(data.get("accent") as Accent);
    setSaved(true);
  }

  if (accent === null) return <p>Loading…</p>;
  if (accent === "failed") {
    return <p role="alert">Your accent could not be loaded. Reload the page to try again.</p>;
  }
  return (
    <div className="flex flex-col gap-3" onChange={() => setSaved(false)}>
      <Form submitLabel="Save accent" onSubmit={save}>
        <AccentSelect defaultValue={accent} />
      </Form>
      <p role="status">{saved && "Saved. Your next exercises will use this accent."}</p>
    </div>
  );
}
