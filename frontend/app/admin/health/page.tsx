"use client";

import { useState } from "react";
import { useLanguage } from "@/components/providers";
import { Loading } from "@/components/states";
import { Button, Page, Status } from "@/components/ui";
import { formatClock, formatDateTime, formatNumber } from "@/util/format";
import { useApi } from "@/util/hooks";

const DATABASES = {
  firestore: ["Firestore", ["Accounts, sites, tours and bookings", "الحسابات والمواقع والجولات والحجوزات"]],
  redis: ["Redis", ["Short-term memory for fast pages", "ذاكرة مؤقتة لتسريع الصفحات"]],
  influxdb: ["InfluxDB", ["Numbers behind the dashboard", "أرقام لوحة التحليلات"]],
  chromadb: ["ChromaDB", ["Search by meaning and review sentiment", "البحث بالمعنى وتحليل الانطباع في التقييمات"]],
};

export default function HealthPage() {
  const { t, language } = useLanguage();
  const monitor = useApi("/health/monitor"); // read when the page opens and again by "Check again", not continuously
  // One call each, so a slow database does not hide the others.
  const checks = {
    firestore: useApi("/health/firestore"),
    redis: useApi("/health/redis"),
    influxdb: useApi("/health/influxdb"),
    chromadb: useApi("/health/chromadb"),
  };
  const all = [...Object.values(checks), monitor];
  const busy = all.some((check) => check.loading);
  return (
    <Page
      title={t("System health", "حالة النظام")}
      note={<span role="status">{busy ? t("Checking…", "جارٍ الفحص…") : <LastChecked language={language} />}</span>}
      actions={
        <Button kind="outline" busy={busy} onClick={() => all.forEach((check) => check.reload())}>
          {t("Check again", "إعادة الفحص")}
        </Button>
      }
    >
      <CacheCard cache={monitor.data?.cache} />
      <ul className="grid gap-5 sm:grid-cols-2">
        {Object.entries(DATABASES).map(([key, [name, purpose]]) => (
          <li key={key} className="rounded-md border border-line p-5">
            <h2 className="text-lg font-semibold">
              <bdi>{name}</bdi>
            </h2>
            <p className="mb-4 text-soft">{t(...purpose)}</p>
            <Result check={checks[key]} />
            <LastCall call={monitor.data?.last_call[key]} />
          </li>
        ))}
      </ul>
    </Page>
  );
}

/** Appears when the answers are in, so the time it starts with is the time of the check. */
function LastChecked({ language }: { language?: any }) {
  const { t } = useLanguage();
  const [time] = useState(() => formatClock(Date.now(), language));
  return t(`Last checked at ${time}`, `آخر فحص: ${time}`);
}

function Result({ check }: { check?: any }) {
  const { t } = useLanguage();
  // An older answer would be misleading here, so an error always wins.
  if (check.error) return <p className="font-semibold text-brand">{t("We couldn't check this database.", "تعذّر فحص قاعدة البيانات هذه.")}</p>;
  if (!check.data) return <Loading />;
  return (
    <>
      <Status value={check.data.status} />
      <p className="mt-2 text-sm text-soft wrap-anywhere">
        <bdi dir="ltr">{check.data.detail}</bdi>
      </p>
    </>
  );
}

/** Hits and misses of the page cache (Redis) since the backend started. */
function CacheCard({ cache }: { cache?: any }) {
  const { t, language } = useLanguage();
  const total = cache ? cache.hits + cache.misses : 0;
  const show = (value) => formatNumber(value, language);
  return (
    <section className="mb-5 rounded-md border border-line p-5">
      <h2 className="text-lg font-semibold">{t("Cache", "الذاكرة المؤقتة")}</h2>
      <p className="mb-4 text-soft">{t("Site pages and search results are cached for 60 seconds: opening the same site, or repeating a search, within a minute is a hit. Counted since the backend started.", "تُخزَّن صفحات المواقع ونتائج البحث لمدة 60 ثانية: فتح الموقع نفسه أو تكرار البحث خلال دقيقة إصابة. العدّ منذ تشغيل الخادم.")}</p>
      {cache ? (
        <dl className="grid grid-cols-2 gap-x-8 gap-y-4 sm:grid-cols-4">
          {[
            [show(cache.hits), t("hits", "إصابات")],
            [show(cache.misses), t("misses", "إخفاقات")],
            [total ? `${show(Math.round((cache.hits / total) * 100))}%` : "—", t("hit rate", "نسبة الإصابة")],
            [cache.state, t("circuit", "الدائرة")],
          ].map(([value, name]) => (
            <div key={name} className="flex flex-col-reverse justify-end">
              <dt className="text-soft">{name}</dt>
              <dd className="font-title text-2xl font-bold">{value}</dd>
            </div>
          ))}
        </dl>
      ) : (
        <Loading />
      )}
    </section>
  );
}

/** The last call made to one database since the backend started, and when. */
function LastCall({ call }: { call?: any }) {
  const { t, language } = useLanguage();
  return (
    <div className="mt-4 border-t border-line pt-3">
      <h3 className="mb-1 text-sm font-semibold">{t("Last call", "آخر طلب")}</h3>
      {call ? (
        <p className="flex justify-between gap-3 text-sm">
          <bdi dir="ltr" className={`min-w-0 wrap-anywhere ${call.ok ? "" : "text-brand"}`}>
            {call.what}
          </bdi>
          <bdi dir="ltr" className="shrink-0 text-soft">
            {formatDateTime(call.at, language)} · {call.ms.toFixed(1)} ms
          </bdi>
        </p>
      ) : (
        <p className="text-sm text-soft">{t("None since the backend started", "لا شيء منذ تشغيل الخادم")}</p>
      )}
    </div>
  );
}
