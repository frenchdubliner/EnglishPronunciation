import { useEffect, useMemo, useRef, useState, type MouseEvent, type ReactNode } from "react";
import type { Exercise, PhonemeScore } from "@/contracts";
import { BAND_LABEL, BAND_STYLE } from "./bands";
import { formatScore } from "./score";
import { scoreSentence, type ScoredLetters, type SentencePart } from "./sentence";
import { SoundDetails } from "./sound-details";

const POPOVER_WIDTH = 320;

const LEADING_PUNCTUATION = /^\S+/;

/** Shown inside the word, so that a full stop never starts a line. */
const punctuationAfter = (part: SentencePart | undefined) =>
  part?.kind === "gap" ? part.text.match(LEADING_PUNCTUATION)?.[0] : undefined;

interface Selection {
  key: string;
  left: number;
  top: number;
  width: number;
}

/** The target sentence. Once graded, each scored group of letters opens its details. */
export function ScoredSentence({
  exercise,
  scores,
  listen,
}: {
  exercise: Exercise;
  scores: PhonemeScore[] | null;
  /** Buttons to hear a word, shown with the details of its sounds. */
  listen: (wordIndex: number) => ReactNode;
}) {
  const parts = useMemo(() => scoreSentence(exercise, scores ?? []), [exercise, scores]);
  const container = useRef<HTMLDivElement>(null);
  const [selected, setSelected] = useState<Selection | null>(null);

  // The position was measured for the old layout. Phones also send `resize` when their address
  // bar hides during scrolling, which changes only the height.
  useEffect(() => {
    let width = window.innerWidth;
    const close = () => {
      if (window.innerWidth !== width) setSelected(null);
      width = window.innerWidth;
    };
    window.addEventListener("resize", close);
    return () => window.removeEventListener("resize", close);
  }, []);

  function toggle(key: string, event: MouseEvent<HTMLButtonElement>) {
    if (selected?.key === key) return setSelected(null);
    const outer = container.current!.getBoundingClientRect();
    const letters = event.currentTarget.getBoundingClientRect();
    const width = Math.min(POPOVER_WIDTH, outer.width);
    const centred = letters.left + letters.width / 2 - outer.left - width / 2;
    setSelected({
      key,
      width,
      left: Math.max(0, Math.min(outer.width - width, centred)),
      top: letters.bottom - outer.top + 10,
    });
  }

  const size = exercise.text.length > 60 ? "text-3xl sm:text-4xl" : "text-4xl sm:text-5xl";
  const layout = `${size} leading-[1.75] font-semibold text-slate-900 sm:leading-[1.75]`;

  if (!scores) {
    return (
      <p lang={langOf(exercise)} className={layout}>
        {parts.map((part) => part.text).join("")}
      </p>
    );
  }
  return (
    <div ref={container} className="relative">
      {/* The coloured letters would be read out one by one. */}
      <p className="sr-only">{exercise.text}</p>
      <div
        role="group"
        aria-label="Your sentence, by sound"
        lang={langOf(exercise)}
        className={layout}
      >
        {parts.map((part, i) =>
          part.kind === "gap" ? (
            <span key={i} aria-hidden>
              {i > 0 ? part.text.replace(LEADING_PUNCTUATION, "") : part.text}
            </span>
          ) : (
            <span key={i} className="inline-block">
              {part.groups.map((group, g) => {
                const key = `${part.index}:${g}`;
                return (
                  <LetterButton
                    key={key}
                    group={group}
                    word={part.text}
                    selection={selected?.key === key ? selected : null}
                    onToggle={(event) => toggle(key, event)}
                    onClose={() => setSelected(null)}
                    accent={exercise.accent}
                    listen={listen(part.index)}
                  />
                );
              })}
              <span aria-hidden>{punctuationAfter(parts[i + 1])}</span>
            </span>
          ),
        )}
      </div>
    </div>
  );
}

interface LetterButtonProps {
  group: ScoredLetters;
  word: string;
  selection: Selection | null;
  accent: Exercise["accent"];
  listen: ReactNode;
  onToggle: (event: MouseEvent<HTMLButtonElement>) => void;
  onClose: () => void;
}

function LetterButton(props: LetterButtonProps) {
  const { group, word, selection, accent, listen, onToggle, onClose } = props;
  const trigger = useRef<HTMLButtonElement>(null);
  const { letters, scores, band } = group;
  if (!band) {
    return (
      <span aria-hidden className="text-slate-500">
        {letters}
      </span>
    );
  }
  const lowest = Math.min(...scores.map((s) => s.score));
  return (
    <>
      <button
        ref={trigger}
        type="button"
        aria-expanded={selection !== null}
        aria-haspopup="dialog"
        aria-label={`“${letters}” in “${word}”: ${formatScore(lowest)} out of 100, ${BAND_LABEL[band]}`}
        onClick={onToggle}
        className={`cursor-pointer rounded-md px-px pb-1.5 leading-tight underline decoration-[3px] underline-offset-6 transition-colors duration-500 hover:brightness-95 focus-visible:outline-3 focus-visible:outline-offset-1 focus-visible:outline-indigo-600 motion-reduce:transition-none ${BAND_STYLE[band]} ${selection ? "ring-2 ring-slate-700" : ""}`}
      >
        {letters}
      </button>
      {selection && (
        <Popover
          selection={selection}
          label={`Sounds in “${letters}”`}
          onClose={onClose}
          trigger={() => trigger.current}
        >
          <SoundDetails scores={scores} accent={accent} />
          {listen}
        </Popover>
      )}
    </>
  );
}

interface PopoverProps {
  selection: Selection;
  label: string;
  trigger: () => HTMLButtonElement | null;
  onClose: () => void;
  children: ReactNode;
}

/** Follows its button in the document, so Tab continues with the next letters. */
function Popover({ selection, label, trigger, onClose, children }: PopoverProps) {
  const box = useRef<HTMLDivElement>(null);

  useEffect(() => box.current?.focus({ preventScroll: true }), []);
  useEffect(() => {
    box.current?.scrollIntoView({ block: "nearest" });
    const closeOutside = (event: PointerEvent) => {
      const target = event.target as Node;
      // The button closes it by itself; closing here too would open it again.
      if (!box.current?.contains(target) && !trigger()?.contains(target)) onClose();
    };
    document.addEventListener("pointerdown", closeOutside);
    return () => document.removeEventListener("pointerdown", closeOutside);
  });

  const closeAndReturn = () => {
    trigger()?.focus();
    onClose();
  };
  return (
    <div
      ref={box}
      role="dialog"
      aria-label={label}
      tabIndex={-1}
      lang="en"
      onKeyDown={(event) => event.key === "Escape" && closeAndReturn()}
      onBlur={(event) => {
        const next = event.relatedTarget;
        if (next && !event.currentTarget.contains(next) && next !== trigger()) onClose();
      }}
      style={{ left: selection.left, top: selection.top, width: selection.width }}
      className="absolute z-10 scroll-mb-4 rounded-xl border border-slate-300 bg-white p-4 text-base leading-normal font-normal text-slate-900 shadow-xl outline-none"
    >
      {children}
      <button
        type="button"
        onClick={closeAndReturn}
        className="mt-3 rounded-md border border-slate-300 px-3 py-1.5 text-sm font-medium hover:bg-slate-100 focus-visible:outline-3 focus-visible:outline-indigo-600"
      >
        Close
      </button>
    </div>
  );
}

const langOf = (exercise: Exercise) => (exercise.accent === "en-GB-RP" ? "en-GB" : "en-US");
