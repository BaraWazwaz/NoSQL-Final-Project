"use client";

import { createContext, useContext, useEffect, useId, useRef, useState , type ReactNode } from "react";
import { post, remove } from "@/util/api";
import { useAction } from "@/util/hooks";
import { explain, forget } from "@/util/validity";
import Photo from "./photo";
import { useLanguage } from "./providers";
import { ErrorNote } from "./states";
import { Button } from "./ui";

// Without a limit, browsers accept years with more than four digits.
const LATEST = { date: "9999-12-31", "datetime-local": "9999-12-31T23:59" };

/** A label with a text box, a list (`options`: { value, label }, or { label, options } for a group) or a large box (`rows`). Everything else goes to the box itself. */
export function Field({ label, hint, options, rows, className = "", ...box }: { label?: any; hint?: any; options?: any; rows?: any; className?: string; [key: string]: any }) {
  const id = useId();
  const Box = options ? "select" : rows ? "textarea" : "input";
  return (
    <div className={`flex min-w-0 flex-col gap-1.5 ${className}`}>
      <label htmlFor={id} className="font-semibold">
        {label}
      </label>
      <Box id={id} rows={rows} aria-describedby={hint ? `${id}-hint` : undefined} className="field" {...box} max={box.max ?? LATEST[box.type]}>
        {options?.map((option) =>
          option.options ? (
            <optgroup key={option.label} label={option.label}>
              {option.options.map(asOption)}
            </optgroup>
          ) : (
            asOption(option)
          ),
        )}
      </Box>
      {hint && (
        <p id={`${id}-hint`} className="text-sm text-soft">
          {hint}
        </p>
      )}
    </div>
  );
}

const asOption = ({ value, label }) => (
  <option key={value} value={value}>
    {label}
  </option>
);

/** The same text in English and Arabic, sent as `name_en` and `name_ar`. One of them is enough. */
export function BilingualField({ label, name, value, required = false, ...rest }: { label?: any; name?: any; value?: any; required?: any; [key: string]: any }) {
  const { t } = useLanguage();
  const hintId = useId();
  const describedBy = required ? hintId : undefined;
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
        aria-describedby={describedBy}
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
        aria-describedby={describedBy}
        {...rest}
      />
      {required && (
        <p id={hintId} className="-mt-2.5 text-sm text-soft sm:col-span-2">
          {t("One language is enough.", "تكفي لغة واحدة.")}
        </p>
      )}
    </div>
  );
}

/** Tick boxes for choosing several places. `options` are the short bodies of a list: { id, name }. `needed` is what to say when none is chosen. */
export function PickMany({ label, hint, options, value, onChange, max = Infinity, needed = "" }: { label?: any; hint?: any; options?: any; value?: any; onChange?: (...args: any[]) => any; max?: any; needed?: any }) {
  const { pick } = useLanguage();
  const toggle = (id) => onChange?.(value.includes(id) ? value.filter((other) => other !== id) : [...value, id]);
  return (
    <fieldset>
      <legend className="mb-1.5 font-semibold">{label}</legend>
      {hint && <p className="mb-2 text-sm text-soft">{hint}</p>}
      <div className="grid gap-x-4 sm:grid-cols-2 lg:grid-cols-3">
        {options.map((option, i) => (
          <label key={option.id} className="flex min-h-11 items-center gap-3 has-disabled:text-soft">
            <input
              ref={(box) => {
                if (i === 0) box?.setCustomValidity(value.length ? "" : needed);
              }}
              disabled={value.length >= max && !value.includes(option.id)}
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
const FormContext = createContext<{ saves: number; setUploading: (busy: boolean) => void }>({ saves: 0, setUploading: () => {} });

const IMAGES = "image/jpeg,image/png,image/webp";

/** The browser's own file box always says "No file chosen" in its own language, so this hides it behind a button. */
export function FileButton({ children, ...input }: { children?: ReactNode; [key: string]: any }) {
  const id = useId();
  return (
    <div>
      <input id={id} type="file" accept={IMAGES} className="peer sr-only" {...input} />
      <label
        htmlFor={id}
        className="inline-flex min-h-11 cursor-pointer items-center rounded-md border-[1.5px] border-ink bg-white px-5 py-2 font-semibold peer-focus-visible:outline-3 peer-focus-visible:outline-offset-2 peer-focus-visible:outline-focus peer-disabled:cursor-progress peer-disabled:border-transparent peer-disabled:bg-line peer-disabled:text-soft hover:bg-line/60"
      >
        {children}
      </label>
    </div>
  );
}

/** Uploads photos and keeps their addresses in `value` (a list of urls). `max={1}` is for a profile picture: a new one takes its place. */
export function PhotosField({ label, value, onChange, max = 20, artId = "" }: { label?: any; value?: any; onChange?: (...args: any[]) => any; max?: any; artId?: any }) {
  const { t } = useLanguage();
  const upload = useAction();
  const { saves, setUploading } = useContext(FormContext);
  const [mine, setMine] = useState({}); // photos uploaded here: url -> how often the form was saved before

  const add = (files: FileList | File[]) =>
    upload.run(async () => {
      setUploading(true);
      try {
        let urls = max === 1 ? [] : value;
        for (const file of [...files].slice(0, max - urls.length)) {
          const { url } = await post("/photos", { file });
          urls = [...urls, url];
          setMine((old) => ({ ...old, [url]: saves }));
          onChange?.(urls);
        }
      } finally {
        setUploading(false);
      }
    });

  const take = (url: string) => {
    onChange?.(value.filter((other) => other !== url));
    // Nothing uses a photo that was uploaded here and never saved, so its file can go too.
    if (mine[url] === saves) remove(url).catch(() => {});
  };

  return (
    <fieldset className="flex flex-col gap-2">
      <legend className="mb-2 font-semibold">{label}</legend>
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
      <FileButton
        multiple={max > 1}
        disabled={upload.busy || (max > 1 && value.length >= max)}
        onChange={(event) => {
          add([...event.target.files]);
          event.target.value = "";
        }}
      >
        {max > 1 ? t("Add photos", "إضافة صور") : value.length ? t("Change photo", "تغيير الصورة") : t("Add a photo", "إضافة صورة")}
      </FileButton>
      <p role="status" className="text-sm text-soft">
        {upload.busy ? t("Uploading…", "جارٍ الرفع…") : t("JPG, PNG or WebP, up to 5 MB.", "صورة JPG أو PNG أو WebP حتى 5 ميغابايت.")}
      </p>
      <ErrorNote error={upload.error} />
    </fieldset>
  );
}

/** The words of a form as { name: text }. */
export const readForm = (form) => Object.fromEntries(new FormData(form));

/** Asks before a link, or a button marked `data-leave`, throws away what was typed into the form. */
function useLeaveGuard(form, changed) {
  const { t } = useLanguage();
  useEffect(() => {
    if (!changed) return;
    const onClick = (event) => {
      const link = event.target.closest("a[href]");
      const leaves = link ? link.target !== "_blank" && !link.hash : form.current.contains(event.target) && event.target.closest("[data-leave]");
      if (!leaves || event.ctrlKey || event.metaKey || event.shiftKey) return;
      if (!window.confirm(t("Leave without saving? What you changed will be lost.", "هل تريد المغادرة دون حفظ؟ ستفقد ما غيّرته."))) {
        event.preventDefault();
        event.stopPropagation();
      }
    };
    const onUnload = (event) => event.preventDefault(); // the browser asks in its own words
    document.addEventListener("click", onClick, true);
    window.addEventListener("beforeunload", onUnload);
    return () => {
      document.removeEventListener("click", onClick, true);
      window.removeEventListener("beforeunload", onUnload);
    };
  }, [form, changed, t]);
}

/** A form that sends itself with `onSend(fields)`, shows the error and stops double clicks. `showSaved` is for forms that stay open, `focusFirst` for forms that open in the middle of a page, and `guard={false}` for forms with nothing to lose. */
export function Form({ submitLabel, onSend, children, extra, disabled = false, showSaved = false, focusFirst = false, guard = true }: { submitLabel?: any; onSend?: (...args: any[]) => any; children?: ReactNode; extra?: any; disabled?: any; showSaved?: any; focusFirst?: any; guard?: any }) {
  const { t, language } = useLanguage();
  const form = useRef<HTMLFormElement>(null);
  const action = useAction();
  const [changed, setChanged] = useState(false);
  const [saves, setSaves] = useState(0);
  const [saved, setSaved] = useState(false);
  const [uploading, setUploading] = useState(false);
  useLeaveGuard(form, guard && changed);
  useEffect(() => {
    if (focusFirst) form.current?.querySelector<HTMLElement>("input, select, textarea")?.focus();
  }, [focusFirst]);
  const touched = () => {
    setSaved(false);
    setChanged(true);
  };
  return (
    <form
      ref={form}
      onInvalidCapture={(event) => explain(event.target, t, language)}
      onInputCapture={(event) => forget([event.target])}
      onClickCapture={(event) => (event.target as Element).closest("[type=submit]") && forget(form.current!.elements)}
      className="flex max-w-3xl flex-col gap-6"
      onSubmit={(event) => {
        event.preventDefault();
        const fields = readForm(event.currentTarget);
        setSaved(false);
        action.run(async () => {
          await onSend?.(fields);
          setSaves(saves + 1);
          setSaved(true);
          setChanged(false);
        });
      }}
      onChange={touched}
      onClick={(event) => (event.target as Element).closest("button:not([type=submit], [data-leave])") && touched()} // some choices are buttons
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
