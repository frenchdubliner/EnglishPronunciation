"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import type { Accent } from "@/contracts";
import { AccentSelect } from "./accent-select";
import { login, register } from "./api";
import { Field, Form, NewPasswordField } from "./form";

export function LoginForm() {
  const router = useRouter();
  const [registering, setRegistering] = useState(false);
  const [sentTo, setSentTo] = useState<string | null>(null);

  async function submit(data: FormData) {
    const email = String(data.get("email"));
    const password = String(data.get("password"));
    if (registering) {
      await register({ email, password, target_accent: data.get("accent") as Accent });
      setSentTo(email);
    } else {
      await login({ email, password });
      router.push("/practice");
    }
  }

  if (sentTo) {
    return (
      <p role="status">
        We sent an email to {sentTo}. Open the link in it to finish creating your account. If it
        does not arrive, check your spam folder, then sign up again after a few minutes.
      </p>
    );
  }

  return (
    <div className="flex flex-col gap-4">
      <h1 className="text-2xl font-semibold">{registering ? "Create an account" : "Log in"}</h1>
      <Form
        key={String(registering)}
        submitLabel={registering ? "Create account" : "Log in"}
        onSubmit={submit}
      >
        <Field label="Email" name="email" type="email" autoComplete="username" />
        {registering ? (
          <>
            <NewPasswordField />
            <AccentSelect />
          </>
        ) : (
          <Field label="Password" name="password" type="password" autoComplete="current-password" />
        )}
      </Form>
      <button
        type="button"
        className="self-start underline"
        onClick={() => setRegistering(!registering)}
      >
        {registering ? "I already have an account" : "Create an account"}
      </button>
      {!registering && (
        <>
          <Link href="/forgot-password" className="self-start underline">
            Forgot your password?
          </Link>
          <p className="text-sm">Just signed up? Open the link in your email first.</p>
        </>
      )}
    </div>
  );
}
