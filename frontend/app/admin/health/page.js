"use client";

import { useLanguage } from "@/components/providers";
import { Loaded } from "@/components/states";
import { Button, Page, Status } from "@/components/ui";
import { useApi } from "@/util/hooks";

const DATABASES = {
  firestore: ["Firestore", ["Accounts, sites, tours and bookings", "الحسابات والمواقع والجولات والحجوزات"]],
  redis: ["Redis", ["Short-term memory for fast pages", "ذاكرة مؤقتة لتسريع الصفحات"]],
  influxdb: ["InfluxDB", ["Numbers behind the dashboard", "أرقام لوحة التحليلات"]],
  chromadb: ["ChromaDB", ["Search by meaning and review sentiment", "البحث بالمعنى وتحليل التقييمات"]],
};

export default function HealthPage() {
  const { t } = useLanguage();
  // One call each, so a slow database does not hide the others.
  const checks = {
    firestore: useApi("/health/firestore"),
    redis: useApi("/health/redis"),
    influxdb: useApi("/health/influxdb"),
    chromadb: useApi("/health/chromadb"),
  };
  return (
    <Page
      title={t("System health", "حالة النظام")}
      actions={
        <Button kind="outline" onClick={() => Object.values(checks).forEach((check) => check.reload())}>
          {t("Check again", "افحص مجددًا")}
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
            <Loaded from={checks[key]}>
              {(health) => (
                <>
                  <Status value={health.status} />
                  <p dir="ltr" className="mt-2 text-start text-sm text-soft wrap-anywhere">
                    {health.detail}
                  </p>
                </>
              )}
            </Loaded>
          </li>
        ))}
      </ul>
    </Page>
  );
}
