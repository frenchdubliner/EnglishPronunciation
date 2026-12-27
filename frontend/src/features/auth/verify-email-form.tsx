"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { confirmRegistration } from "./api";
import { Field, Form } from "./form";
import { tokenFromUrl } from "./token";

export function VerifyEmailForm() {
  const router = useRouter();

  return (
    <div className="flex flex-col gap-4">
      <h1 className="text-2xl font-semibold">Confirm your email</h1>
      <p>Enter the password you chose when you signed up.</p>
      <Form
        submitLabel="Finish creating my account"
        onSubmit={async (data) => {
          await confirmRegistration({
            token: tokenFromUrl(),
            password: String(data.get("password")),
          });
          router.push("/practice");
        }}
      >
        <Field label="Password" name="password" type="password" autoComplete="current-password" />
      </Form>
      <Link href="/login" className="self-start underline">
        Sign up again
      </Link>
    </div>
  );
}
