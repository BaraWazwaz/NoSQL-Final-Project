"use client";

import { useId, useState } from "react";
import { useLanguage } from "./providers";
import { Button } from "./ui";

const IDEAS = [
  ["History", "تاريخ"],
  ["Archaeology", "آثار"],
  ["Hiking", "مشي"],
  ["Nature", "طبيعة"],
  ["Food", "طعام"],
  ["Art", "فن"],
  ["Photography", "تصوير"],
  ["Religion", "أديان"],
].map((words) => ({ id: words[0].toLowerCase(), words }));
const MOST = 20; // the API takes no more

/** Words that describe what the visitor likes; "For you" on the home page follows them. */
export default function InterestsField({ value, onChange }: { value?: any; onChange?: (...args: any[]) => any }) {
  const { t } = useLanguage();
  const id = useId();
  const [word, setWord] = useState("");
  const nameOf = (interest) => t(...(IDEAS.find(({ id: idea }) => idea === interest)?.words || [interest, interest]));
  const toggle = (interest) =>
    onChange?.(value.includes(interest) ? value.filter((other) => other !== interest) : [...value, interest].slice(0, MOST));
  const add = () => {
    const text = word.trim().toLowerCase();
    if (text && !value.includes(text)) toggle(text);
    setWord("");
  };
  const shown = [...new Set([...IDEAS.map((idea) => idea.id), ...value])];
  const full = value.length >= MOST;
  return (
    <fieldset>
      <legend className="font-semibold">{t("Interests, optional", "الاهتمامات، اختيارية")}</legend>
      <p className="mb-2 text-sm text-soft">{t("We use them to suggest places to you.", "نستخدمها لنقترح عليك أماكن تناسبك.")}</p>
      <div className="flex flex-wrap gap-2">
        {shown.map((interest) => (
          <button
            key={interest}
            type="button"
            aria-pressed={value.includes(interest)}
            disabled={full && !value.includes(interest)}
            onClick={() => toggle(interest)}
            className="min-h-11 rounded-md border border-soft px-4 hover:bg-line/60 disabled:bg-line disabled:text-soft aria-pressed:border-olive aria-pressed:bg-olive aria-pressed:font-semibold aria-pressed:text-white"
          >
            {nameOf(interest)}
          </button>
        ))}
      </div>
      <label htmlFor={id} className="mt-4 mb-1.5 block">
        {t("Something else", "اهتمام آخر")}
      </label>
      <div className="flex max-w-sm gap-2">
        <input
          id={id}
          value={word}
          maxLength={40}
          disabled={full}
          onBlur={add} // so a typed word is not lost without pressing "Add"
          onChange={(event) => setWord(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter") {
              event.preventDefault();
              add();
            }
          }}
          className="field"
        />
        <Button kind="outline" onClick={add} disabled={full}>
          {t("Add", "إضافة")}
        </Button>
      </div>
      {full && <p className="mt-2 text-sm text-soft">{t(`You can choose up to ${MOST}.`, `يمكنك اختيار ${MOST} على الأكثر.`)}</p>}
    </fieldset>
  );
}
