import type { ReactNode } from "react";
import { RequireUser } from "@/features/auth";

/** Every page in this folder requires a login. The folder name is not part of the URL. */
export default function MemberLayout({ children }: { children: ReactNode }) {
  return <RequireUser>{children}</RequireUser>;
}
