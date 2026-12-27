import { describe, expect, it } from "vitest";
import { alignWord } from "./align";

/** "k n=n i=aɪ f=f e": each letter group with its sounds; silent letters stand alone. */
function show(text: string, phonemes: string): string {
  const symbols = phonemes.split(" ");
  return alignWord(text, symbols)
    .map(({ letters, phonemes: own }) =>
      own.length ? `${letters}=${own.map((i) => symbols[i]).join("+")}` : letters,
    )
    .join(" ");
}

describe("alignWord", () => {
  // Phonemes are what backend/app/modules/grading/g2p.py returns.
  it.each([
    ["though", "ð əʊ", "th=ð ough=əʊ"],
    ["through", "θ ɹ uː", "th=θ r=ɹ ough=uː"],
    ["tough", "t ʌ f", "t=t ou=ʌ gh=f"],
    ["six", "s ɪ k s", "s=s i=ɪ x=k+s"],
    ["exam", "ɪ ɡ z æ m", "e=ɪ x=ɡ+z a=æ m=m"],
    ["make", "m eɪ k", "m=m a=eɪ k=k e"],
    ["cute", "k j uː t", "c=k u=j+uː t=t e"],
    ["knife", "n aɪ f", "k n=n i=aɪ f=f e"],
    ["island", "aɪ l ə n d", "i=aɪ s l=l a=ə n=n d=d"],
    ["lamb", "l æ m", "l=l a=æ m=m b"],
    ["would", "w ʊ d", "w=w oul=ʊ d=d"],
    ["one", "w ʌ n", "o=w+ʌ n=n e"],
    ["nation", "n eɪ ʃ ə n", "n=n a=eɪ ti=ʃ o=ə n=n"],
    ["seashells", "s iː ʃ ɛ l z", "s=s ea=iː sh=ʃ e=ɛ ll=l s=z"],
    ["wished", "w ɪ ʃ t", "w=w i=ɪ sh=ʃ ed=t"],
    ["finger", "f ɪ ŋ ɡ ɐ", "f=f i=ɪ n=ŋ g=ɡ er=ɐ"],
    ["singer", "s ɪ ŋ ɐ", "s=s i=ɪ ng=ŋ er=ɐ"],
    ["rhythm", "ɹ ɪ ð ə m", "rh=ɹ y=ɪ th=ð m=ə+m"],
    ["queue", "k j uː", "q=k ueue=j+uː"],
    ["car", "k ɑː", "c=k ar=ɑː"],
    ["car", "k ɑːɹ", "c=k ar=ɑːɹ"],
    ["water", "w ɔː t ɐ", "w=w a=ɔː t=t er=ɐ"],
    ["water", "w ɔː ɾ ɚ", "w=w a=ɔː t=ɾ er=ɚ"],
    ["button", "b ʌ ʔ n̩", "b=b u=ʌ tt=ʔ on=n̩"],
    ["little", "l ɪ t əl", "l=l i=ɪ tt=t le=əl"],
  ])("aligns %s /%s/", (text, phonemes, expected) => {
    expect(show(text, phonemes)).toBe(expected);
  });

  it("keeps capitals, accents and punctuation", () => {
    expect(show("Don't", "d əʊ n t")).toBe("D=d o=əʊ n=n ' t=t");
    expect(show("café", "k æ f eɪ")).toBe("c=k a=æ f=f é=eɪ");
    expect(show("cafe\u0301", "k æ f eɪ")).toBe("c=k a=æ f=f é=eɪ");
    expect(show("well-known", "w ɛ l n əʊ n")).toBe("w=w e=ɛ ll=l - k n=n ow=əʊ n=n");
  });

  it("colours a whole word when its letters do not show its sounds", () => {
    expect(show("25", "t w ɛ n t ɪ f aɪ v")).toBe("25=t+w+ɛ+n+t+ɪ+f+aɪ+v");
    expect(show("TV", "t iː v iː")).toBe("TV=t+iː+v+iː");
    expect(show("Dr.", "d ɒ k t ɐ")).toBe("Dr.=d+ɒ+k+t+ɐ");
    expect(show("&", "æ n d")).toBe("&=æ+n+d");
  });

  it("never loses or repeats a letter or a sound, whatever the input", () => {
    const texts = ["strengths", "a", "e", "zzzz", "Привет", "😀 ok", "İx", "", "o'er", "ßtraße"];
    const sounds = ["ə", "ʃ s t", "aɪ aɪ aɪ aɪ aɪ aɪ aɪ aɪ aɪ aɪ aɪ aɪ", "unknown b", "k s θ s"];
    for (const text of texts) {
      for (const phonemes of sounds.map((s) => s.split(" "))) {
        const groups = alignWord(text, phonemes);
        expect(groups.map((g) => g.letters).join("")).toBe(text.normalize("NFC"));
        if (text) expect(groups.flatMap((g) => g.phonemes)).toEqual(phonemes.map((_, i) => i));
      }
    }
  });
});
