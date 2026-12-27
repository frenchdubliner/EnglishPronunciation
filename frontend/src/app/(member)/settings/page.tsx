import { AccentForm } from "@/features/auth";
import { ResetProgress } from "@/features/practice";

export default function SettingsPage() {
  return (
    <div className="flex flex-col gap-10">
      <h1 className="text-2xl font-semibold">Settings</h1>
      <section className="flex flex-col gap-3">
        <h2 className="text-xl font-semibold">Accent</h2>
        <p>
          You can switch at any time without losing anything. Sound scores are kept separately for
          each accent; your level and streak are shared.
        </p>
        <AccentForm />
      </section>
      <section className="flex flex-col gap-3">
        <h2 className="text-xl font-semibold">Reset progress</h2>
        <p>
          Start again from level 1. This deletes your XP, streak, recordings and sound scores, in
          both accents. Your account and chosen accent stay.
        </p>
        <ResetProgress />
      </section>
    </div>
  );
}
