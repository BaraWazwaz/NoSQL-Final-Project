"use client";

import { useId, useState } from "react";
import { useLanguage } from "./providers";
import { Button } from "./ui";

const IDEAS = [
  ["history", "تاريخ"],
  ["archaeology", "آثار"],
  ["hiking", "المشي"],
  ["nature", "طبيعة"],
  ["food", "طعام"],
  ["art", "فن"],
  ["photography", "تصوير"],
  ["religion", "دين"],
];

/** Words that describe what the visitor likes; "For you" on the home page follows them. */
export default function InterestsField({ value, onChange }) {
  const { t } = useLanguage();
  const id = useId();
  const [word, setWord] = useState("");
  const nameOf = (interest) => t(interest, IDEAS.find(([english]) => english === interest)?.[1] || interest);
  const toggle = (interest) =>
    onChange(value.includes(interest) ? value.filter((other) => other !== interest) : [...value, interest].slice(0, 20));
  const add = () => {
    const text = word.trim().toLowerCase();
    if (text && !value.includes(text)) toggle(text);
    setWord("");
  };
  const shown = [...new Set([...IDEAS.map(([english]) => english), ...value])];
  return (
    <fieldset>
      <legend className="mb-2 font-semibold">{t("Interests", "الاهتمامات")}</legend>
      <div className="flex flex-wrap gap-2">
        {shown.map((interest) => (
          <button
            key={interest}
            type="button"
            aria-pressed={value.includes(interest)}
            onClick={() => toggle(interest)}
            className="min-h-11 rounded-md border border-soft px-4 hover:bg-line/60 aria-pressed:border-olive aria-pressed:bg-olive aria-pressed:font-semibold aria-pressed:text-white"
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
          onChange={(event) => setWord(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === "Enter") {
              event.preventDefault();
              add();
            }
          }}
          className="field"
        />
        <Button kind="outline" onClick={add}>
          {t("Add", "أضف")}
        </Button>
      </div>
    </fieldset>
  );
}
