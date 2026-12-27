"use client";

import { formatNumber } from "@/util/format";
import { useLanguage } from "./providers";

/** Upright bars with their numbers; the highest is darker. Many bars scroll sideways. bars: [{ name, value, key? }] */
export function BarChart({ bars }) {
  const { language, t } = useLanguage();
  const highest = Math.max(0, ...bars.map((bar) => bar.value));
  if (!highest) return <p className="py-8 text-soft">{t("Nothing recorded for these choices.", "لا توجد بيانات لهذه الاختيارات.")}</p>;
  return (
    <div className="overflow-x-auto pb-1">
      <ul className="flex h-64 min-w-full items-stretch gap-1.5 sm:gap-2">
        {bars.map((bar) => (
          <li key={bar.key || bar.name} className="flex max-w-24 min-w-12 flex-1 sm:min-w-10 flex-col-reverse items-center gap-1.5 text-center">
            <span className="text-xs whitespace-nowrap text-soft sm:text-sm">{bar.name}</span>
            <span
              aria-hidden="true"
              className={`w-full rounded-t-[3px] ${bar.value === highest ? "bg-brand" : "bg-brand-soft"}`}
              style={{ height: `${(Math.max(0, bar.value) / highest) * 78}%` }}
            />
            <span className="text-sm font-semibold">{formatNumber(bar.value, language)}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

/** A ranking as lying bars. rows: [{ id, name, value }] */
export function RankChart({ rows }) {
  const { language, t } = useLanguage();
  const highest = Math.max(0, ...rows.map((row) => row.value));
  if (!highest) return <p className="py-8 text-soft">{t("Nothing recorded for these choices.", "لا توجد بيانات لهذه الاختيارات.")}</p>;
  return (
    <ol className="flex flex-col gap-4">
      {rows.map((row) => (
        <li key={row.id}>
          <div className="flex justify-between gap-3">
            <span>{row.name}</span>
            <strong>{formatNumber(row.value, language)}</strong>
          </div>
          <div aria-hidden="true" className="mt-1 h-2 overflow-hidden rounded-sm bg-olive-tint">
            <div className="h-full rounded-sm bg-olive" style={{ width: `${(Math.max(0, row.value) / highest) * 100}%` }} />
          </div>
        </li>
      ))}
    </ol>
  );
}
