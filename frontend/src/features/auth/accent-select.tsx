import type { Accent } from "@/contracts";

const ACCENTS: Record<Accent, string> = {
  "en-GB-RP": "British (Received Pronunciation)",
  "en-US-GA": "American (General American)",
};

/** The form field is named "accent". */
export function AccentSelect({ defaultValue }: { defaultValue?: Accent }) {
  return (
    <label className="flex flex-col gap-1">
      Accent to practise
      <select name="accent" defaultValue={defaultValue} className="rounded border px-3 py-2">
        {Object.entries(ACCENTS).map(([value, label]) => (
          <option key={value} value={value}>
            {label}
          </option>
        ))}
      </select>
    </label>
  );
}
