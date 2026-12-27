import type { Metadata } from "next";

export const metadata: Metadata = { title: "Recording credits" };

const LINK = "underline";

/** Required by the licences. Keep in step with content/data/audio/CREDITS.md in the backend. */
export default function CreditsPage() {
  return (
    <div className="flex flex-col gap-4">
      <h1 className="text-2xl font-semibold">Recording credits</h1>
      <p>
        The sentences are spoken by real people, recorded for public speech collections. We trimmed
        the recordings, converted them to 16 kHz and made them equally loud.
      </p>
      <h2 className="text-lg font-semibold">British English</h2>
      <p>
        <a className={LINK} href="https://doi.org/10.17638/datacat.liverpool.ac.uk/681">
          ARU Speech Corpus
        </a>
        , University of Liverpool, by Simone Graetzer, Gary Seiffert and Carl Hopkins. Licensed under{" "}
        <a className={LINK} href="https://creativecommons.org/licenses/by/3.0/">
          CC BY 3.0
        </a>
        .
      </p>
      <h2 className="text-lg font-semibold">American English</h2>
      <p>
        <a className={LINK} href="http://www.festvox.org/cmu_arctic/">
          CMU ARCTIC
        </a>
        , speaker RMS. Copyright (c) 2004 Carnegie Mellon University. All rights reserved. Used with
        permission under its free licence, and provided without any warranty.
      </p>
    </div>
  );
}
