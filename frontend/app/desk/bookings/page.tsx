"use client";

import { useState } from "react";
import BookingRows from "@/components/booking-rows";
import { Field } from "@/components/fields";
import { useLanguage } from "@/components/providers";
import { Empty, Loaded } from "@/components/states";
import { Page, useStatusName } from "@/components/ui";
import { useApi, useNow } from "@/util/hooks";

const STATUSES = ["PENDING_PAYMENT", "PAID", "ATTENDED", "CANCELLED", "EXPIRED"];

export default function DeskBookingsPage() {
  const { t } = useLanguage();
  const nameOf = useStatusName();
  const now = useNow(60000);
  const [when, setWhen] = useState("next");
  const [status, setStatus] = useState("");
  const [words, setWords] = useState("");
  const bookings = useApi("/bookings");
  const wanted = words.trim().toLowerCase();

  const fits = (booking) => {
    const next = Date.parse(booking.window_end) >= now;
    const { visitor, listing, id } = booking;
    const texts = [visitor.name.en, visitor.name.ar, listing.title.en, listing.title.ar, id];
    return (
      (!when || (when === "next") === next) && (!status || booking.status === status) && texts.some((text) => text?.toLowerCase().includes(wanted))
    );
  };

  return (
    <Page title={t("Bookings", "الحجوزات")}>
      <div className="mb-7 grid grid-cols-2 gap-4 lg:grid-cols-4">
        <Field
          className="col-span-2"
          type="search"
          label={t("Visitor, tour or guesthouse", "الزائر أو الجولة أو بيت الضيافة")}
          maxLength={80}
          value={words}
          onChange={(event) => setWords(event.target.value)}
        />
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
          label={t("Status", "الحالة")}
          value={status}
          onChange={(event) => setStatus(event.target.value)}
          options={[{ value: "", label: t("All statuses", "كل الحالات") }, ...STATUSES.map((value) => ({ value, label: nameOf(value) }))]}
        />
      </div>
      <Loaded from={bookings}>
        {(all) => {
          const found = all.filter(fits);
          const list = when === "past" ? found.reverse() : found;
          return list.length ? (
            <>
              <p role="status" className="mb-3 text-soft">{t(`Bookings: ${list.length}`, `عدد الحجوزات: ${list.length}`)}</p>
              <BookingRows bookings={list} base="/desk/bookings" showVisitor />
            </>
          ) : (
            <Empty title={t("No bookings match", "لا توجد حجوزات مطابقة")}>
              <p>{t("Try other words, another time or another status.", "جرّب كلمات أخرى أو موعدًا آخر أو حالة أخرى.")}</p>
            </Empty>
          );
        }}
      </Loaded>
    </Page>
  );
}
