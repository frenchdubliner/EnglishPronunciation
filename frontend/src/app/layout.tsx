import type { Metadata } from "next";
import Link from "next/link";
import type { ReactNode } from "react";
import { AccountNav } from "@/features/auth";
import "./globals.css";

export const metadata: Metadata = { title: "Pronunciation Trainer" };

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <body className="mx-auto max-w-3xl p-6">
        <nav className="mb-8 flex gap-4">
          <Link href="/practice">Practice</Link>
          <Link href="/progress">Progress</Link>
          <div className="ml-auto flex gap-4">
            <AccountNav />
          </div>
        </nav>
        <main>{children}</main>
        <footer className="mt-12 text-sm text-slate-600">
          <Link href="/credits" className="underline">
            Recording credits
          </Link>
        </footer>
      </body>
    </html>
  );
}
