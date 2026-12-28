"use client";

import { useState } from "react";
import BookingRows from "@/components/booking-rows";
import { useLanguage } from "@/components/providers";
import { Empty, Loaded } from "@/components/states";
import { Button, Choices, Page } from "@/components/ui";
import { useApi, useNow } from "@/util/hooks";

export default function MyBookingsPage() {
  const { t } = useLanguage();
  const bookings = useApi("/bookings/mine");
  const now = useNow(60000);
  const [view, setView] = useState("next");
  return (
    <Page title={t("My bookings", "حجوزاتي")}>
      <Loaded from={bookings}>
        {(all) => {
          const isNext = (booking) => ["PENDING_PAYMENT", "PAID"].includes(booking.status) && Date.parse(booking.window_end) > now;
          const next = all.filter(isNext);
          const list = view === "next" ? next : all.filter((booking) => !isNext(booking)).reverse();
          return (
            <>
              <Choices
                label={t("Which bookings", "أي الحجوزات")}
                value={view}
                onChange={setView}
                options={[
                  { value: "next", label: `${t("Upcoming", "القادمة")} (${next.length})` },
                  { value: "past", label: `${t("Past and cancelled", "السابقة والملغاة")} (${all.length - next.length})` },
                ]}
              />
              <div className="mt-6">
                {list.length ? (
                  <BookingRows bookings={list} base="/bookings" />
                ) : (
                  <Empty title={view === "next" ? t("No upcoming bookings", "لا توجد حجوزات قادمة") : t("Nothing here yet", "لا يوجد شيء هنا بعد")}>
                    <Button href="/tours">{t("Browse tours", "تصفح الجولات")}</Button>
                  </Empty>
                )}
              </div>
            </>
          );
        }}
      </Loaded>
    </Page>
  );
}
