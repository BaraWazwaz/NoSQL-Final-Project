"use client";

import { useState } from "react";
import { query } from "@/util/api";
import { dayEdge, toDateInput } from "@/util/format";
import { useApi } from "@/util/hooks";
import { TourCard, TourGrid } from "./cards";
import { Field } from "./fields";
import { useLanguage } from "./providers";
import { Empty, Loaded } from "./states";
import { Page, useStatusName } from "./ui";

const STATUSES = ["SCHEDULED", "RUNNING", "COMPLETED", "CANCELLED"];

/** Every tour, soonest first, starting from today. The API filters by site and dates; the status is chosen here. */
export default function TourList({ title, hrefOf, actions }) {
  const { t, pick } = useLanguage();
  const nameOf = useStatusName();
  const [today] = useState(() => toDateInput(Date.now()));
  const [status, setStatus] = useState("SCHEDULED");
  const [site, setSite] = useState("");
  const [from, setFrom] = useState(today);
  const [to, setTo] = useState("");
  const sites = useApi("/sites");
  const tours = useApi(
    `/tours${query({
      site_id: site,
      from_date: dayEdge(from),
      to_date: dayEdge(to, true),
    })}`,
  );

  return (
    <Page title={title} actions={actions}>
      <div className="mb-9 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Field
          label={t("Site", "الموقع")}
          value={site}
          onChange={(event) => setSite(event.target.value)}
          options={[
            { value: "", label: t("Every site", "كل المواقع") },
            ...(sites.data || []).map((place) => ({ value: place.id, label: pick(place.name) })),
          ]}
        />
        <Field
          label={t("Status", "الحالة")}
          value={status}
          onChange={(event) => {
            setStatus(event.target.value);
            // Finished tours are in the past, so "from today" would hide them all.
            if (event.target.value !== "SCHEDULED" && from === today) setFrom("");
            if (event.target.value === "SCHEDULED" && !from) setFrom(today);
          }}
          options={[{ value: "", label: t("Any status", "كل الحالات") }, ...STATUSES.map((value) => ({ value, label: nameOf(value) }))]}
        />
        <Field type="date" label={t("From", "من")} value={from} max={to || undefined} onChange={(event) => setFrom(event.target.value)} />
        <Field type="date" label={t("To", "إلى")} value={to} min={from || undefined} onChange={(event) => setTo(event.target.value)} />
      </div>
      <Loaded from={tours}>
        {(all) => {
          const list = status ? all.filter((tour) => tour.status === status) : all;
          return list.length ? (
            <TourGrid>
              {list.map((tour) => (
                <TourCard key={tour.id} tour={tour} href={hrefOf?.(tour)} />
              ))}
            </TourGrid>
          ) : (
            <Empty title={t("No tours match", "لا توجد جولات مطابقة")}>
              <p>{t("Try another site or other dates.", "جرّب موقعًا آخر أو تواريخ أخرى.")}</p>
            </Empty>
          );
        }}
      </Loaded>
    </Page>
  );
}
