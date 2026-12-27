"use client";

import { useState } from "react";
import BookingRows from "@/components/booking-rows";
import { Field } from "@/components/fields";
import { useLanguage } from "@/components/providers";
import { Empty, Loaded } from "@/components/states";
import { Page, useStatusName } from "@/components/ui";
import { query } from "@/util/api";
import { formatDate } from "@/util/format";
import { useApi, useNow } from "@/util/hooks";

const STATUSES = ["PENDING_PAYMENT", "PAID", "ATTENDED", "CANCELLED", "EXPIRED"];

export default function DeskBookingsPage() {
  const { t, pick, language } = useLanguage();
  const nameOf = useStatusName();
  const now = useNow(60000);
  const [when, setWhen] = useState("next");
  const [by, setBy] = useState("status"); // the API filters by one thing at a time
  const [value, setValue] = useState("");
  const bookings = useApi(`/bookings${query({ [by]: value })}`);
  const visitors = useApi(by === "visitor_id" ? "/accounts?role=VISITOR" : null);
  const tours = useApi(by === "listing_id" ? "/tours" : null);
  const houses = useApi(by === "listing_id" ? "/guesthouses" : null);

  const choices = {
    status: STATUSES.map((status) => ({ value: status, label: nameOf(status) })),
    visitor_id: (visitors.data || []).map((visitor) => ({ value: visitor.id, label: pick(visitor.name) })),
    listing_id: [
      ...(houses.data || []).map((house) => ({ value: house.id, label: pick(house.name) })),
      ...(tours.data || []).map((tour) => ({ value: tour.id, label: `${pick(tour.title)}, ${formatDate(tour.starts_at, language)}` })),
    ],
  }[by];

  return (
    <Page title={t("Bookings", "الحجوزات")}>
      <div className="mb-7 grid gap-4 sm:grid-cols-3">
        <Field
          label={t("When", "الموعد")}
          value={when}
          onChange={(event) => setWhen(event.target.value)}
          options={[
            { value: "next", label: t("Today and later", "اليوم وما بعده") },
            { value: "past", label: t("Past", "السابقة") },
            { value: "", label: t("Any time", "كل المواعيد") },
          ]}
        />
        <Field
          label={t("Filter by", "التصفية حسب")}
          value={by}
          onChange={(event) => {
            setBy(event.target.value);
            setValue("");
          }}
          options={[
            { value: "status", label: t("Status", "الحالة") },
            { value: "visitor_id", label: t("Visitor", "الزائر") },
            { value: "listing_id", label: t("Tour or guesthouse", "الجولة أو بيت الضيافة") },
          ]}
        />
        <Field
          label={{ status: t("Status", "الحالة"), visitor_id: t("Visitor", "الزائر"), listing_id: t("Tour or guesthouse", "الجولة أو بيت الضيافة") }[by]}
          value={value}
          onChange={(event) => setValue(event.target.value)}
          options={[{ value: "", label: t("All", "الكل") }, ...choices]}
        />
      </div>
      <Loaded from={bookings}>
        {(all) => {
          const isNext = (booking) => Date.parse(booking.window_end) >= now;
          const list = when === "next" ? all.filter(isNext) : when === "past" ? all.filter((b) => !isNext(b)).reverse() : all;
          return list.length ? (
            <>
              <p className="mb-3 text-soft">{t(`Bookings: ${list.length}`, `عدد الحجوزات: ${list.length}`)}</p>
              <BookingRows bookings={list} base="/desk/bookings" showVisitor />
            </>
          ) : (
            <Empty title={t("No bookings match", "لا توجد حجوزات مطابقة")} />
          );
        }}
      </Loaded>
    </Page>
  );
}
