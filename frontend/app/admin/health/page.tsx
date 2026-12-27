"use client";

import { useState } from "react";
import { useLanguage } from "@/components/providers";
import { Loading } from "@/components/states";
import { Button, Page, Status } from "@/components/ui";
import { formatClock } from "@/util/format";
import { useApi } from "@/util/hooks";

const DATABASES = {
  firestore: ["Firestore", ["Accounts, sites, tours and bookings", "الحسابات والمواقع والجولات والحجوزات"]],
  redis: ["Redis", ["Short-term memory for fast pages", "ذاكرة مؤقتة لتسريع الصفحات"]],
  influxdb: ["InfluxDB", ["Numbers behind the dashboard", "أرقام لوحة التحليلات"]],
  chromadb: ["ChromaDB", ["Search by meaning and review sentiment", "البحث بالمعنى وتحليل الانطباع في التقييمات"]],
};

export default function HealthPage() {
  const { t, language } = useLanguage();
  // One call each, so a slow database does not hide the others.
  const checks = {
    firestore: useApi("/health/firestore"),
    redis: useApi("/health/redis"),
    influxdb: useApi("/health/influxdb"),
    chromadb: useApi("/health/chromadb"),
  };
  const all = Object.values(checks);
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
      <ul className="grid gap-5 sm:grid-cols-2">
        {Object.entries(DATABASES).map(([key, [name, purpose]]) => (
          <li key={key} className="rounded-md border border-line p-5">
            <h2 className="text-lg font-semibold">
              <bdi>{name}</bdi>
            </h2>
            <p className="mb-4 text-soft">{t(...purpose)}</p>
            <Result check={checks[key]} />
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
