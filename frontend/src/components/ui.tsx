"use client";

import { useEffect, useId, useLayoutEffect, useRef , type ReactNode } from "react";
import Link from "next/link";
import { cityName, formatNumber } from "@/util/format";
import Icon from "./icon";
import Photo from "./photo";
import { useLanguage } from "./providers";

const KINDS = {
  main: "bg-brand text-white hover:bg-brand-dark",
  outline: "border-[1.5px] border-ink bg-white text-ink hover:bg-line/60",
  danger: "border-[1.5px] border-brand bg-white text-brand hover:bg-brand-tint",
};

/** A button, or a link that looks like one when it gets `href`. */
export function Button({ kind = "main", href, className = "", busy = false, disabled = false, type = "button", children, ...rest }: { kind?: any; href?: any; className?: string; busy?: any; disabled?: any; type?: any; children?: ReactNode; [key: string]: any }) {
  const look = `inline-flex min-h-11 items-center justify-center gap-2 rounded-md px-5 py-2 text-center font-semibold transition-colors aria-busy:cursor-progress disabled:cursor-not-allowed disabled:border-transparent disabled:bg-line disabled:text-soft ${KINDS[kind]} ${className}`;
  if (href) {
    return (
      <Link href={href} className={look} {...rest}>
        {children}
      </Link>
    );
  }
  return (
    // A busy button is not `disabled`, because that would take the keyboard focus away; useAction() ignores a second press.
    <button type={type} disabled={disabled} aria-disabled={busy || undefined} aria-busy={busy || undefined} className={look} {...rest}>
      {busy && <span aria-hidden="true" className="size-4 animate-spin rounded-full border-2 border-current border-e-transparent motion-reduce:animate-none" />}
      {children}
    </button>
  );
}

export function TextLink({ className = "", ...rest }: { className?: string; href: any; [key: string]: any }) {
  return <Link className={`font-semibold text-brand underline underline-offset-4 hover:text-brand-dark ${className}`} {...rest} />;
}

/** The width every page keeps to. */
export function Wrap({ className = "", ...rest }: { className?: string; [key: string]: any }) {
  return <div className={`mx-auto w-full max-w-6xl px-5 sm:px-8 ${className}`} {...rest} />;
}

export function useTitle(title) {
  useEffect(() => {
    if (title) document.title = title;
  }, [title]);
}

let firstPage = true;

/** A new page starts at its title, so a screen reader says where the person is. The first page of a visit starts at the top as usual. */
function useTitleFocus() {
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    if (!firstPage && document.activeElement === document.body) heading.current?.focus({ preventScroll: true });
    firstPage = false;
  }, []);
  return heading;
}

/** A plain page: title, an optional line under it, and buttons at the end of the row. */
export function Page({ title, note, actions, children }: { title?: any; note?: any; actions?: any; children?: ReactNode }) {
  useTitle(title);
  const heading = useTitleFocus();
  return (
    <Wrap className="py-8 sm:py-10">
      <div className="mb-7 flex flex-wrap items-end justify-between gap-4">
        <div className="min-w-0">
          <h1 ref={heading} tabIndex={-1} className="text-3xl leading-tight font-bold wrap-anywhere outline-none rtl:leading-normal">{title}</h1>
          {note && <div className="mt-1.5 text-soft">{note}</div>}
        </div>
        {actions && <div className="flex flex-wrap gap-3">{actions}</div>}
      </div>
      {children}
    </Wrap>
  );
}

/** A page about one thing: its picture across the top, then the title. */
export function PicturePage({ photo, id, title, note, children }: { photo?: any; id?: any; title?: any; note?: any; children?: ReactNode }) {
  useTitle(title);
  const heading = useTitleFocus();
  return (
    <>
      <div className="h-56 overflow-hidden sm:h-72">
        <Photo wide photo={photo} id={id} className="size-full" />
      </div>
      <div className="stitch" />
      <Wrap className="py-9">
        <h1 ref={heading} tabIndex={-1} className="text-3xl leading-tight font-bold wrap-anywhere outline-none sm:text-4xl rtl:leading-normal">{title}</h1>
        {note && <div className="mt-2 flex flex-col items-start gap-1.5 text-soft">{note}</div>}
        {children}
      </Wrap>
    </>
  );
}

export function Section({ title, actions, children, className = "" }: { title?: any; actions?: any; children?: ReactNode; className?: string }) {
  return (
    <section className={className}>
      <div className="mb-4 flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
        <h2 className="text-xl font-semibold sm:text-2xl">{title}</h2>
        {actions}
      </div>
      {children}
    </section>
  );
}

export function Price({ amount }: { amount?: any }) {
  const { language } = useLanguage();
  return <bdi dir="ltr">₪{formatNumber(amount, language)}</bdi>;
}

export function City({ city }: { city?: any }) {
  const { language } = useLanguage();
  return cityName(city, language);
}

const STATUSES = {
  // tours
  SCHEDULED: ["Scheduled", "مجدولة", "olive"],
  RUNNING: ["Running now", "جارية الآن", "solid"],
  COMPLETED: ["Completed", "منتهية", "grey"],
  // bookings
  PENDING_PAYMENT: ["Waiting for payment", "بانتظار الدفع", "red"],
  PAID: ["Paid", "مدفوع", "olive"],
  ATTENDED: ["Attended", "تم الحضور", "solid"],
  CANCELLED: ["Cancelled", "تم الإلغاء", "grey"],
  EXPIRED: ["Expired", "انتهت المهلة", "grey"],
  // reviews
  POSITIVE: ["Positive", "إيجابي", "olive"],
  NEUTRAL: ["Neutral", "محايد", "grey"],
  NEGATIVE: ["Negative", "سلبي", "red"],
  // databases
  UP: ["Working", "تعمل", "olive"],
  DOWN: ["Not answering", "لا تستجيب", "red"],
};
const TONES = {
  olive: "bg-olive-tint text-olive",
  solid: "bg-olive text-white",
  red: "bg-brand-tint text-brand",
  grey: "bg-line/70 text-soft",
};

export const useStatusName = () => {
  const { t } = useLanguage();
  return (status) => t(...STATUSES[status]);
};

export function Status({ value }: { value?: any }) {
  const name = useStatusName();
  return (
    <span className={`inline-block rounded px-2 py-0.5 text-sm font-semibold whitespace-nowrap ${TONES[STATUSES[value][2]]}`}>
      {name(value)}
    </span>
  );
}

/** `part` is how much of the star is reached: 1 or more fills it, from 0.25 up to 0.75 fills half. */
function Star({ part, className }: { part?: any; className?: string }) {
  if (part < 0.25 || part >= 0.75) return <Icon name={part >= 0.75 ? "starFull" : "star"} className={className} />;
  return (
    <span className="relative">
      <Icon name="star" className={className} />
      <span className="absolute inset-y-0 start-0 flex w-1/2 overflow-hidden">
        <Icon name="starFull" className={className} />
      </span>
    </span>
  );
}

export function Stars({ rating, className = "size-5" }: { rating?: any; className?: string }) {
  const { t } = useLanguage();
  return (
    <span role="img" aria-label={t(`${rating} out of 5`, `${rating} من 5`)} className="inline-flex text-brand">
      {[1, 2, 3, 4, 5].map((n) => (
        <Star key={n} part={rating - n + 1} className={className} />
      ))}
    </span>
  );
}

/** A window over the page. It closes with Escape, the button, or `onClose`. */
export function Dialog({ title, onClose, children }: { title?: any; onClose?: (...args: any[]) => any; children?: ReactNode }) {
  const { t } = useLanguage();
  const box = useRef<HTMLDialogElement>(null);
  const id = useId();
  // A layout effect, so the window closes while it is still on the page and the focus returns to the button that opened it.
  useLayoutEffect(() => {
    const dialog = box.current!;
    dialog.showModal();
    return () => dialog.close();
  }, []);
  return (
    <dialog
      ref={box}
      aria-labelledby={id}
      // Escape is handled here because Chrome closes the window on a second Escape whatever onCancel says.
      onKeyDown={(event) => {
        if (event.key !== "Escape") return;
        event.preventDefault();
        onClose?.();
      }}
      // The back gesture on a phone.
      onCancel={(event) => {
        event.preventDefault();
        onClose?.();
      }}
      className="m-auto w-[min(32rem,calc(100vw-2rem))] rounded-md p-6 text-ink backdrop:bg-ink/60"
    >
      <div className="mb-4 flex items-start justify-between gap-4">
        <h2 id={id} className="text-xl font-semibold">
          {title}
        </h2>
        <button type="button" onClick={onClose} aria-label={t("Close", "إغلاق")} className="-m-2.5 grid size-11 place-items-center">
          <Icon name="close" />
        </button>
      </div>
      {children}
    </dialog>
  );
}

/** Buttons where one is chosen: [{ value, label }]. */
export function Choices({ label, options, value, onChange }: { label?: any; options?: any; value?: any; onChange?: (...args: any[]) => any }) {
  return (
    <div role="group" aria-label={label} className="flex flex-wrap gap-2">
      {options.map((option) => (
        <button
          key={option.value}
          type="button"
          aria-pressed={option.value === value}
          onClick={() => onChange?.(option.value)}
          className="min-h-11 rounded-md border-[1.5px] border-ink bg-white px-4 font-semibold hover:bg-line/60 aria-pressed:bg-ink aria-pressed:text-white"
        >
          {option.label}
        </button>
      ))}
    </div>
  );
}

/** A table that scrolls sideways on narrow screens. */
export function Table({ label, head, wide = true, children }: { label?: any; head?: any; wide?: any; children?: ReactNode }) {
  return (
    <div role="region" aria-label={label} tabIndex={0} className="overflow-x-auto rounded-md border border-line">
      <table className={`w-full text-start ${wide ? "min-w-2xl" : ""}`}>
        <thead>
          <tr className="border-b border-ink text-sm">
            {head.map((name, i) => (
              <th key={i} scope="col" className="px-4 py-3 text-start font-semibold">
                {name}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="[&_td]:px-4 [&_td]:py-3 [&_tr]:border-t [&_tr]:border-line [&_tr:first-child]:border-t-0">{children}</tbody>
      </table>
    </div>
  );
}
