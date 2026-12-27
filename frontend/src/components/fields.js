"use client";

import { createContext, useContext, useId, useState } from "react";
import { post, remove } from "@/util/api";
import { useAction } from "@/util/hooks";
import Photo from "./photo";
import { useLanguage } from "./providers";
import { ErrorNote } from "./states";
import { Button } from "./ui";

// Without a limit, browsers accept years with more than four digits.
const LATEST = { date: "9999-12-31", "datetime-local": "9999-12-31T23:59" };

/** A label with a text box, a list (`options`) or a large box (`rows`). Everything else goes to the box itself. */
export function Field({ label, hint, options, rows, className = "", ...box }) {
  const id = useId();
  const Box = options ? "select" : rows ? "textarea" : "input";
  return (
    <div className={`flex min-w-0 flex-col gap-1.5 ${className}`}>
      <label htmlFor={id} className="font-semibold">
        {label}
      </label>
      <Box id={id} rows={rows} aria-describedby={hint ? `${id}-hint` : undefined} className="field" {...box} max={box.max ?? LATEST[box.type]}>
        {options?.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </Box>
      {hint && (
        <p id={`${id}-hint`} className="text-sm text-soft">
          {hint}
        </p>
      )}
    </div>
  );
}

/** The same text in English and Arabic, sent as `name_en` and `name_ar`. One of them is enough. */
export function BilingualField({ label, name, value, required = false, ...rest }) {
  const { t } = useLanguage();
  const [english, setEnglish] = useState(value?.en || "");
  const [arabic, setArabic] = useState(value?.ar || "");
  return (
    <div className="grid gap-4 sm:grid-cols-2">
      <Field
        label={`${label} (${t("English", "بالإنجليزية")})`}
        name={`${name}_en`}
        value={english}
        onChange={(event) => setEnglish(event.target.value)}
        required={required && !arabic.trim()}
        dir="ltr"
        lang="en"
        {...rest}
      />
      <Field
        label={`${label} (${t("Arabic", "بالعربية")})`}
        name={`${name}_ar`}
        value={arabic}
        onChange={(event) => setArabic(event.target.value)}
        required={required && !english.trim()}
        dir="rtl"
        lang="ar"
        {...rest}
      />
    </div>
  );
}

/** Tick boxes for choosing several places. `options` are the short bodies of a list: { id, name }. */
export function PickMany({ label, hint, options, value, onChange }) {
  const { pick } = useLanguage();
  const toggle = (id) => onChange(value.includes(id) ? value.filter((other) => other !== id) : [...value, id]);
  return (
    <fieldset>
      <legend className="mb-1.5 font-semibold">{label}</legend>
      {hint && <p className="mb-2 text-sm text-soft">{hint}</p>}
      <div className="grid gap-x-4 sm:grid-cols-2 lg:grid-cols-3">
        {options.map((option) => (
          <label key={option.id} className="flex min-h-11 items-center gap-3">
            <input
              type="checkbox"
              checked={value.includes(option.id)}
              onChange={() => toggle(option.id)}
              className="size-5 shrink-0 accent-brand"
            />
            {pick(option.name)}
          </label>
        ))}
      </div>
    </fieldset>
  );
}

// Tells the photo boxes of a form how often it was saved, and the form that a photo is still on its way.
const FormContext = createContext({ saves: 0, setUploading: () => {} });

const IMAGES = "image/jpeg,image/png,image/webp";

/** Uploads photos and keeps their addresses in `value` (a list of urls). `max={1}` is for a profile picture: a new one takes its place. */
export function PhotosField({ label, value, onChange, max = 20, artId = "" }) {
  const { t } = useLanguage();
  const id = useId();
  const upload = useAction();
  const { saves, setUploading } = useContext(FormContext);
  const [mine, setMine] = useState({}); // photos uploaded here: url -> how often the form was saved before

  const add = (files) =>
    upload.run(async () => {
      setUploading(true);
      try {
        let urls = max === 1 ? [] : value;
        for (const file of [...files].slice(0, max - urls.length)) {
          const { url } = await post("/photos", { file });
          urls = [...urls, url];
          setMine((old) => ({ ...old, [url]: saves }));
          onChange(urls);
        }
      } finally {
        setUploading(false);
      }
    });

  const take = (url) => {
    onChange(value.filter((other) => other !== url));
    // Nothing uses a photo that was uploaded here and never saved, so its file can go too.
    if (mine[url] === saves) remove(url).catch(() => {});
  };

  return (
    <div className="flex flex-col gap-2">
      <label htmlFor={id} className="font-semibold">
        {label}
      </label>
      {value.length > 0 && (
        <ul className="flex flex-wrap gap-3">
          {value.map((url, i) => (
            <li key={url} className="flex w-36 flex-col gap-2">
              <Photo photo={{ url }} id={artId} className="h-24 w-36 rounded-md" />
              {max > 1 && (
                <Button
                  kind="outline"
                  disabled={upload.busy}
                  onClick={() => take(url)}
                  aria-label={t(`Remove photo ${i + 1}`, `إزالة الصورة ${i + 1}`)}
                  className="text-sm"
                >
                  {t("Remove", "إزالة")}
                </Button>
              )}
            </li>
          ))}
        </ul>
      )}
      <input
        id={id}
        type="file"
        accept={IMAGES}
        multiple={max > 1}
        disabled={upload.busy}
        onChange={(event) => {
          add([...event.target.files]);
          event.target.value = "";
        }}
        className="field file:me-3 file:rounded file:border-0 file:bg-line file:px-3 file:py-1 file:font-semibold"
      />
      <p className="text-sm text-soft">
        {upload.busy ? t("Uploading…", "جارٍ الرفع…") : t("JPG, PNG or WebP, up to 5 MB.", "صورة JPG أو PNG أو WebP حتى 5 ميغابايت.")}
      </p>
      <ErrorNote error={upload.error} />
    </div>
  );
}

/** The words of a form as { name: text }. */
export const readForm = (form) => Object.fromEntries(new FormData(form));

/** A form that sends itself with `onSend(fields)`, shows the error and stops double clicks. `showSaved` is for forms that stay open. */
export function Form({ submitLabel, onSend, children, extra, disabled = false, showSaved = false }) {
  const { t } = useLanguage();
  const action = useAction();
  const [saves, setSaves] = useState(0);
  const [saved, setSaved] = useState(false);
  const [uploading, setUploading] = useState(false);
  return (
    <form
      className="flex max-w-3xl flex-col gap-6"
      onSubmit={(event) => {
        event.preventDefault();
        const fields = readForm(event.currentTarget);
        setSaved(false);
        action.run(async () => {
          await onSend(fields);
          setSaves(saves + 1);
          setSaved(true);
        });
      }}
      onChange={() => setSaved(false)}
    >
      <FormContext value={{ saves, setUploading }}>{children}</FormContext>
      <ErrorNote error={action.error} />
      {showSaved && saved && (
        <p role="status" className="font-semibold text-olive">
          {t("Saved", "تم الحفظ")}
        </p>
      )}
      <div className="flex flex-wrap gap-3">
        <Button type="submit" busy={action.busy} disabled={disabled || uploading}>
          {submitLabel}
        </Button>
        {extra}
      </div>
    </form>
  );
}
