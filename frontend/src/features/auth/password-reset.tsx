"use client";

import Link from "next/link";
import { useState } from "react";
import { confirmPasswordReset, requestPasswordReset } from "./api";
import { Field, Form, NewPasswordField } from "./form";
import { tokenFromUrl } from "./token";

export function ForgotPasswordForm() {
  const [sent, setSent] = useState(false);

  if (sent) {
    return <p role="status">If that email has an account, a reset link is on its way.</p>;
  }
  return (
    <div className="flex flex-col gap-4">
      <h1 className="text-2xl font-semibold">Reset your password</h1>
      <Form
        submitLabel="Email me a reset link"
        onSubmit={async (data) => {
          await requestPasswordReset(String(data.get("email")));
          setSent(true);
        }}
      >
        <Field label="Email" name="email" type="email" autoComplete="username" />
      </Form>
    </div>
  );
}

export function ResetPasswordForm() {
  const [done, setDone] = useState(false);

  if (done) {
    return (
      <p role="status">
        Password changed. <Link href="/login" className="underline">Log in</Link>
      </p>
    );
  }
  return (
    <div className="flex flex-col gap-4">
      <h1 className="text-2xl font-semibold">Choose a new password</h1>
      <Form
        submitLabel="Change password"
        onSubmit={async (data) => {
          await confirmPasswordReset({ token: tokenFromUrl(), new_password: String(data.get("password")) });
          setDone(true);
        }}
      >
        <NewPasswordField />
      </Form>
      <Link href="/forgot-password" className="self-start underline">
        Request a new link
      </Link>
    </div>
  );
}
