"use client";

import { useState, type ComponentProps, type FormEvent, type ReactNode } from "react";

interface FormProps {
  submitLabel: string;
  onSubmit: (data: FormData) => Promise<void>;
  children: ReactNode;
}

/** Runs `onSubmit`, disables the button meanwhile, and shows the error if it throws. */
export function Form({ submitLabel, onSubmit, children }: FormProps) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    setBusy(true);
    setError(null);
    try {
      await onSubmit(data);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Something went wrong");
    } finally {
      setBusy(false);
    }
  }

  // method="post" keeps passwords out of the URL if submitted before JavaScript has loaded.
  return (
    <form method="post" onSubmit={handleSubmit} className="flex max-w-sm flex-col gap-4">
      {children}
      {error && (
        <p role="alert" className="text-red-700">
          {error}
        </p>
      )}
      <button
        type="submit"
        disabled={busy}
        className="rounded bg-blue-700 px-4 py-2 text-white disabled:opacity-50"
      >
        {submitLabel}
      </button>
    </form>
  );
}

export function Field({ label, ...input }: { label: string } & ComponentProps<"input">) {
  return (
    <label className="flex flex-col gap-1">
      {label}
      <input required className="rounded border px-3 py-2" {...input} />
    </label>
  );
}

export function NewPasswordField() {
  return (
    <Field
      label="New password (at least 10 characters)"
      name="password"
      type="password"
      autoComplete="new-password"
      minLength={10}
      maxLength={128}
    />
  );
}
