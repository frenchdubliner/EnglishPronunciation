/**
 * Common English spellings of each phoneme sequence, for lining letters up with sounds.
 *
 * Keys are eSpeak symbols, several of them separated by spaces when one spelling stands for a
 * sequence. Letters that are silent in a spelling ("k" in "knife") are left out here and listed
 * in SILENT, so they stay uncoloured. An unlisted spelling still gets aligned, only less exactly.
 */

const CONSONANTS: Record<string, string> = {
  b: "b bb pb",
  d: "d dd ed",
  dʒ: "j g gg dg d di dj gi",
  f: "f ff ph gh",
  h: "h wh j",
  j: "y i j",
  k: "k c ck cc ch q qu que cq kk cu cch x",
  l: "l ll",
  m: "m mm",
  n: "n nn",
  p: "p pp ph gh",
  r: "r rr rh",
  s: "s ss c sc z st sth x sch",
  t: "t tt th ed d",
  tʃ: "ch tch t c ti cz",
  v: "v vv f ph",
  w: "w wh u o",
  x: "ch gh kh h j",
  z: "z zz s ss x sth cz",
  ð: "th",
  ŋ: "n ng ngue",
  ɡ: "g gg gu gue gh",
  ɹ: "r rr rh rrh",
  ɾ: "t tt d dd",
  ʃ: "sh shi s ss ci ti ssi si sci ch sch xi ce chsi",
  ʒ: "s si z g j zi zh ti",
  ʔ: "t tt",
  θ: "th",
  nʲ: "n gn nn ni ny",
  ɡʲ: "g gu gg",
  ɬ: "l ll",
};

const VOWELS: Record<string, string> = {
  aɪ: "i y ie ye igh uy ui ei eigh ai eye ey ae",
  aɪə: "ia io ie iu ire ir yre yr ier iar iro i y ai eir oir",
  aʊ: "ou ow ough au ao",
  eɪ: "a ai ay ei ey ea eigh aigh e et er ae au ee",
  ɔɪ: "oi oy uoy eu",
  iː: "e ee ea ie ei ey i eo ae oe is y ay",
  i: "y i e ie ey ee ea ei ay",
  iə: "ear eer ere ier eir ea eu ia io eo ie e i iu ir er ea'",
  uː: "u oo ou ue ew o ui oe eu ough ous ieu",
  æ: "a ai au e i",
  ɔ: "o a au aw ou ough oa",
  ɔː: "or ore oor our oar ar aw au augh ough a al o ure oo ou u ur eur eor oa arr orr ou're",
  ɔːɹ: "or ore oor our oar ar orr arr aur eor",
  ɑː: "a ar al au ear er o ah arr aar e ea oh i ach",
  ɑːɹ: "ar ear er arr aar are ahr",
  ɒ: "o a ou au ow e en ach",
  ɑ̃: "an en ant ent on am em",
  ɔ̃: "on om ont en",
  ɛ: "e ea a ai ay ie eo ei u ae",
  eə: "are err air ear ere eir ar a aer ea ayer ai er e ey're ae ayor",
  əʊ: "o oa ow oe ough ou ew au eau ot oo eo aux ows",
  ɜː: "er ir ur ear or our yr err irr urr ere olo eur irre u e o",
  ɪ: "i y e ie ui u o a ei ey ai ee ia ea",
  ʊ: "oo u ou o or oul",
  ʊɹ: "ure our oor ur eur oure ou're",
  ʌ: "u o ou oo oe a au",
  ə: "a e i o u y ai eo ou ei oi au er or ar ur re our ure ir yr oar r eu eou ae ough",
  o: "o oa ow oe eau au",
};

/** One spelling that stands for several sounds, and letters whose name is spoken. */
const SEQUENCES: Record<string, string> = {
  "k s": "x xc xs",
  "ɡ z": "x xh",
  "k ʃ": "x xi",
  "t s": "z zz",
  "w ʌ": "o",
  "w ɒ": "o",
  "w ɑː": "oi oy",
  "w aɪə": "oir",
  "w aɪɚ": "oir",
  "j uː": "u ue ew eu eau ui ueue iew ewe ugh uu you ut",
  "j ʊ": "u",
  "j ə": "u",
  "j ɔː": "ure ur eu eur u",
  "j ʊɹ": "ure ur eu eur",
  "ə m": "m",
  "ə n": "n",
  "ə l": "l le",
};

/** Vowels that differ between accents or in their eSpeak symbol, but not in spelling. */
const SAME_SPELLING: Record<string, string> = {
  aɪɚ: "aɪə",
  oʊ: "əʊ",
  ɪɹ: "iə",
  ɛɹ: "eə",
  ɚ: "ə",
  ɐ: "ə",
  ᵻ: "ɪ",
  ɪː: "iː",
  iːː: "iː",
  ɛː: "eə",
};

const SYLLABIC: Record<string, string> = {
  əl: "l ll le el al il ol ul yl ell all les ael",
  "n̩": "n nn on en in an un ain",
};

export const VOWEL_SYMBOLS: ReadonlySet<string> = new Set([
  ...Object.keys(VOWELS),
  ...Object.keys(SAME_SPELLING),
  ...Object.keys(SYLLABIC),
]);

const TABLE = new Map<string, ReadonlySet<string>>(
  Object.entries({ ...CONSONANTS, ...VOWELS, ...SYLLABIC, ...SEQUENCES }).map(
    ([sounds, spellings]) => [sounds, new Set(spellings.split(" "))],
  ),
);
for (const [symbol, like] of Object.entries(SAME_SPELLING)) TABLE.set(symbol, TABLE.get(like)!);

export const isSpelling = (letters: string, sounds: string): boolean =>
  TABLE.get(sounds)?.has(letters) ?? false;

/** Letters that are usually silent in these places. The letter to test is matched last. */
const SILENT: { letter: string; before: RegExp; after: RegExp }[] = [
  { letter: "k", before: /(^|[^a-z])$/, after: /^n/ }, // knife
  { letter: "g", before: /(^|[aeiou])$/, after: /^n/ }, // gnome, sign
  { letter: "w", before: /(^|[^a-z]|s)$/, after: /^(r|ho|or)/ }, // write, who, sword
  { letter: "w", before: /s$/, after: /^er/ }, // answer
  { letter: "w", before: /^t$/, after: /^o$/ }, // two
  { letter: "p", before: /(^|[^a-z])$/, after: /^[snt]/ }, // psychology
  { letter: "p", before: /[ei]$/, after: /^t/ }, // receipt
  { letter: "m", before: /^$/, after: /^n/ }, // mnemonic
  { letter: "b", before: /m$/, after: /^/ }, // lamb
  { letter: "b", before: /[eou]$/, after: /^t/ }, // doubt
  { letter: "n", before: /m$/, after: /^/ }, // autumn
  { letter: "t", before: /[sf]$/, after: /^(en|le|l|m)/ }, // listen, castle, often
  { letter: "l", before: /[aou]$/, after: /^[kmfvd]/ }, // talk, half, could
  { letter: "h", before: /(^|[^a-z]|ex|[aeiou])$/, after: /^/ }, // hour, exhaust
  { letter: "s", before: /[aeiou]$/, after: /^(l|c)/ }, // island, viscount
  { letter: "c", before: /[sx]$/, after: /^[eiyl]/ }, // scene, muscle
  { letter: "d", before: /n$/, after: /^[nskw]/ }, // Wednesday, handsome
  { letter: "u", before: /[gb]$/, after: /^[eiya]/ }, // guess, build
  { letter: "e", before: /[a-z]$/, after: /^([sd]?$|[^a-z])/ }, // make, clothes
];

export const isUsuallySilent = (word: string, index: number): boolean =>
  SILENT.some(
    ({ letter, before, after }) =>
      word[index] === letter &&
      before.test(word.slice(0, index)) &&
      after.test(word.slice(index + 1)),
  );
