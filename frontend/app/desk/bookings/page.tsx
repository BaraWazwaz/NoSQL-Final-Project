"use client";

import { useState } from "react";
import BookingRows from "@/components/booking-rows";
import { Field } from "@/components/fields";
import { useLanguage } from "@/components/providers";
import ShowMore from "@/components/show-more";
import { Empty, Loaded } from "@/components/states";
import { Page, useStatusName } from "@/components/ui";
import { query } from "@/util/api";
import { dayEdge, toDateInput } from "@/util/format";
import { useApi } from "@/util/hooks";

const STATUSES = ["PENDING_PAYMENT", "PAID", "ATTENDED", "CANCELLED", "EXPIRED"];
const DAY = 86400000;

/** The desk's bookings. The server filters by status and by the dates the bookings start between; the kind and the words are filtered here. */
export default function DeskBookingsPage() {
  const { t } = useLanguage();
  const nameOf = useStatusName();
  const [today] = useState(() => toDateInput(Date.now()));
  const [from, setFrom] = useState(today);
  const [to, setTo] = useState("");
  const [status, setStatus] = useState("");
  const [kind, setKind] = useState("");
  const [words, setWords] = useState("");
  const bookings = useApi(`/bookings${query({ status, from_date: dayEdge(from), to_date: dayEdge(to, true) })}`);
  const wanted = words.trim().toLowerCase();

  /** Quick choices for the two dates. */
  const preset = (value) => {
    setFrom(value === "next" ? today : "");
    setTo(value === "past" ? toDateInput(Date.parse(today) - DAY) : "");
  };
  const when = !from && !to ? "any" : from === today && !to ? "next" : !from && to === toDateInput(Date.parse(today) - DAY) ? "past" : "custom";

  const fits = ({ visitor, listing, id }) =>
    (!kind || listing.type === kind) && [visitor.name.en, visitor.name.ar, listing.title.en, listing.title.ar, id].some((text) => text?.toLowerCase().includes(wanted));

  return (
    <Page title={t("Bookings", "الحجوزات")} note={t("Starting between the dates, soonest first", "التي تبدأ بين التاريخين، الأقرب أولًا")}>
      <div className="mb-7 grid grid-cols-2 gap-4 lg:grid-cols-6">
        <Field
          className="col-span-2 lg:col-span-3"
          type="search"
          label={t("Visitor, tour or guesthouse", "الزائر أو الجولة أو بيت الضيافة")}
          maxLength={80}
          value={words}
          onChange={(event) => setWords(event.target.value)}
        />
        <Field
          className="lg:col-span-1"
          label={t("Kind", "النوع")}
          value={kind}
          onChange={(event) => setKind(event.target.value)}
          options={[
            { value: "", label: t("Tours and stays", "الجولات والإقامات") },
            { value: "TOUR", label: t("Tours", "الجولات") },
            { value: "GUESTHOUSE", label: t("Stays", "الإقامات") },
          ]}
        />
        <Field
          className="col-span-2 lg:col-span-2"
          label={t("Status", "الحالة")}
          value={status}
          onChange={(event) => setStatus(event.target.value)}
          options={[{ value: "", label: t("All statuses", "كل الحالات") }, ...STATUSES.map((value) => ({ value, label: nameOf(value) }))]}
        />
        <Field
          label={t("When", "الموعد")}
          value={when}
          onChange={(event) => preset(event.target.value)}
          options={[
            { value: "next", label: t("Today and later", "اليوم وما بعده") },
            { value: "past", label: t("Past", "السابقة") },
            { value: "any", label: t("Any time", "كل المواعيد") },
            ...(when === "custom" ? [{ value: "custom", label: t("These dates", "هذه التواريخ") }] : []),
          ]}
        />
        <Field className="lg:col-span-1" type="date" label={t("From", "من")} value={from} max={to || undefined} onChange={(event) => setFrom(event.target.value)} />
        <Field className="lg:col-span-1" type="date" label={t("To", "إلى")} value={to} min={from || undefined} onChange={(event) => setTo(event.target.value)} />
      </div>
      <Loaded from={bookings}>
        {(all) => {
          const found = all.filter(fits);
          const list = !from && to ? found.reverse() : found;
          return list.length ? (
            <>
              <p role="status" className="mb-3 text-soft">{t(`Bookings: ${list.length}`, `عدد الحجوزات: ${list.length}`)}</p>
              <ShowMore key={`${status}${kind}${wanted}${from}${to}`} list={list}>
                {(shown) => <BookingRows bookings={shown} base="/desk/bookings" showVisitor />}
              </ShowMore>
            </>
          ) : (
            <Empty title={t("No bookings match", "لا توجد حجوزات مطابقة")}>
              <p>{t("Try other words, other dates or another status.", "جرّب كلمات أخرى أو تواريخ أخرى أو حالة أخرى.")}</p>
            </Empty>
          );
        }}
      </Loaded>
    </Page>
  );
}
