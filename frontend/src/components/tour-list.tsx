"use client";

import { useState } from "react";
import { query } from "@/util/api";
import { dayEdge, toDateInput } from "@/util/format";
import { useApi } from "@/util/hooks";
import { TourCard, TourGrid } from "./cards";
import { Field } from "./fields";
import { useLanguage } from "./providers";
import ShowMore from "./show-more";
import { Empty, Loaded } from "./states";
import { Page, useStatusName } from "./ui";

const STATUSES = ["SCHEDULED", "RUNNING", "COMPLETED", "CANCELLED"];

/** Every tour, soonest first, starting from today. `startWith` is the status chosen at first. The API filters by site and dates; the status is chosen here. */
export default function TourList({ title, hrefOf, actions, startWith = "SCHEDULED" }: { title?: any; hrefOf?: any; actions?: any; startWith?: any }) {
  const { t, pick } = useLanguage();
  const nameOf = useStatusName();
  const [today] = useState(() => toDateInput(Date.now()));
  const [status, setStatus] = useState(startWith);
  const [site, setSite] = useState("");
  const [from, setFrom] = useState(today);
  const [to, setTo] = useState("");
  const [words, setWords] = useState("");
  const sites = useApi("/sites");
  const tours = useApi(
    `/tours${query({
      site_id: site,
      from_date: dayEdge(from),
      to_date: dayEdge(to, true),
    })}`,
  );

  const wanted = words.trim().toLowerCase();
  const found = tours.data?.filter(
    (tour) =>
      (!status || tour.status === status) &&
      [tour.title.en, tour.title.ar, tour.guide.name.en, tour.guide.name.ar].some((text) => text?.toLowerCase().includes(wanted)),
  );

  return (
    <Page title={title} actions={actions}>
      <div className="mb-9 grid grid-cols-2 gap-4 lg:grid-cols-4">
        <Field
          className="col-span-2 lg:col-span-4"
          type="search"
          label={t("Tour or guide", "الجولة أو المرشد")}
          maxLength={80}
          value={words}
          onChange={(event) => setWords(event.target.value)}
        />
        <Field
          label={t("Site", "الموقع")}
          value={site}
          onChange={(event) => setSite(event.target.value)}
          options={[
            { value: "", label: t("All sites", "كل المواقع") },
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
          options={[{ value: "", label: t("All statuses", "كل الحالات") }, ...STATUSES.map((value) => ({ value, label: nameOf(value) }))]}
        />
        <Field type="date" label={t("From", "من")} value={from} max={to || undefined} onChange={(event) => setFrom(event.target.value)} />
        <Field type="date" label={t("To", "إلى")} value={to} min={from || undefined} onChange={(event) => setTo(event.target.value)} />
      </div>
      <h2 className="sr-only">{t("Results", "النتائج")}</h2>
      <p role="status" className="sr-only">
        {found && t(`Results: ${found.length}`, `عدد النتائج: ${found.length}`)}
      </p>
      <Loaded from={tours}>
        {() =>
          found.length ? (
            <ShowMore key={`${status}${site}${from}${to}${wanted}`} list={found} step={24}>
              {(shown) => (
                <TourGrid>
                  {shown.map((tour) => (
                    <TourCard key={tour.id} tour={tour} href={hrefOf?.(tour)} />
                  ))}
                </TourGrid>
              )}
            </ShowMore>
          ) : (
            <Empty title={t("No tours match", "لا توجد جولات مطابقة")}>
              <p>{t("Try other words, another site or other dates.", "جرّب كلمات أخرى أو موقعًا آخر أو تواريخ أخرى.")}</p>
            </Empty>
          )
        }
      </Loaded>
    </Page>
  );
}
