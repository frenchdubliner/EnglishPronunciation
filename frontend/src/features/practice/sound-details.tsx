import type { Accent, PhonemeScore } from "@/contracts";
import { BAND_LABEL } from "./bands";
import { hintFor } from "./hints";
import { bandOf, formatScore } from "./score";

/** What was scored for one group of letters, and how to improve it. */
export function SoundDetails({ scores, accent }: { scores: PhonemeScore[]; accent: Accent }) {
  return (
    <ul className="flex flex-col gap-4">
      {scores.map((score) => (
        <Sound key={score.phoneme_index} score={score} accent={accent} />
      ))}
    </ul>
  );
}

function Sound({ score, accent }: { score: PhonemeScore; accent: Accent }) {
  const { expected, heard } = score;
  const band = bandOf(score.score);
  const hint = hintFor(expected, accent);
  return (
    <li>
      <p className="flex items-baseline justify-between gap-3">
        <span>
          <span className="text-xl font-semibold">/{expected}/</span>
          {hint && <span className="text-slate-600"> as in {hint.example}</span>}
        </span>
        <span className="shrink-0 font-semibold tabular-nums">
          {formatScore(score.score)}
          <span className="font-normal text-slate-600"> / 100</span>
        </span>
      </p>
      {band === "good" ? (
        <p className="mt-1">{BAND_LABEL.good}. Nothing to change here.</p>
      ) : (
        <>
          {heard !== expected && (
            <p className="mt-1">
              {heard === null ? "This sound was not heard." : `It sounded more like /${heard}/.`}
            </p>
          )}
          {hint && <p className="mt-1">{hint.tip}</p>}
        </>
      )}
    </li>
  );
}
