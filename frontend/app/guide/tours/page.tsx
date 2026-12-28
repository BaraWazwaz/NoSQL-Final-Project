"use client";

import { useState } from "react";
import { TourCard, TourGrid } from "@/components/cards";
import { useLanguage, useSession } from "@/components/providers";
import { Empty, Loaded } from "@/components/states";
import { Button, Choices, Page } from "@/components/ui";
import { useApi } from "@/util/hooks";

export default function MyToursPage() {
  const { t } = useLanguage();
  const { account } = useSession();
  const tours = useApi("/tours");
  const [view, setView] = useState("open");
  const create = <Button href="/guide/tours/new">{t("New tour", "جولة جديدة")}</Button>;
  return (
    <Page title={t("My tours", "جولاتي")} actions={create}>
      <Loaded from={tours}>
        {(all) => {
          const own = all.filter((tour) => tour.guide.id === account.id);
          const open = own.filter((tour) => tour.status === "SCHEDULED" || tour.status === "RUNNING");
          const list = view === "open" ? open : own.filter((tour) => !open.includes(tour)).reverse();
          return (
            <>
              <Choices
                label={t("Which tours", "أي الجولات")}
                value={view}
                onChange={setView}
                options={[
                  { value: "open", label: `${t("Upcoming", "القادمة")} (${open.length})` },
                  { value: "closed", label: `${t("Completed and cancelled", "المنتهية والملغاة")} (${own.length - open.length})` },
                ]}
              />
              <h2 className="sr-only">{t("Results", "النتائج")}</h2>
              <div className="mt-7">
                {list.length ? (
                  <TourGrid>
                    {list.map((tour) => (
                      <TourCard key={tour.id} tour={tour} own href={`/guide/tours/${tour.id}`} />
                    ))}
                  </TourGrid>
                ) : (
                  <Empty title={t("No tours here yet", "لا توجد جولات هنا بعد")} />
                )}
              </div>
            </>
          );
        }}
      </Loaded>
    </Page>
  );
}
