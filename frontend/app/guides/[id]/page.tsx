"use client";

import { useState } from "react";
import { useParams } from "next/navigation";
import { PlaceLinks, TourCard, TourGrid } from "@/components/cards";
import LoadPage from "@/components/load-page";
import { Avatar } from "@/components/photo";
import { useLanguage } from "@/components/providers";
import { RatingLine, ReviewList, averageOf } from "@/components/reviews";
import { Loaded } from "@/components/states";
import { Page, Section } from "@/components/ui";
import { useApi } from "@/util/hooks";

export default function GuidePage() {
  const { id } = useParams();
  const guide = useApi(`/guides/${id}`);
  return <LoadPage from={guide}>{(data) => <Guide guide={data} />}</LoadPage>;
}

function Guide({ guide }: { guide?: any }) {
  const { t, pick } = useLanguage();
  const [now] = useState(() => new Date().toISOString());
  const tours = useApi(`/tours?from_date=${now}`);
  const reviews = useApi(`/reviews?target_id=${guide.id}`);
  return (
    <Page title={pick(guide.name)} note={reviews.data?.length > 0 && <RatingLine average={averageOf(reviews.data)} count={reviews.data.length} />}>
      <div className="flex flex-col gap-12">
        <div className="flex flex-wrap items-start gap-6">
          <Avatar person={guide} className="size-24 text-3xl" />
          {guide.bio && <p className="max-w-prose min-w-60 flex-1 text-lg">{pick(guide.bio)}</p>}
        </div>
        <Section title={t("Upcoming tours", "الجولات القادمة")}>
          <Loaded from={tours}>
            {(all) => {
              const own = all.filter((tour) => tour.guide.id === guide.id && tour.status === "SCHEDULED");
              return own.length ? (
                <TourGrid>
                  {own.map((tour) => (
                    <TourCard key={tour.id} tour={tour} />
                  ))}
                </TourGrid>
              ) : (
                <p className="text-soft">{t("No tours planned yet.", "لا توجد جولات قادمة بعد.")}</p>
              );
            }}
          </Loaded>
        </Section>
        {guide.expertise.length > 0 && (
          <Section title={t("Sites this guide knows", "المواقع التي يعرفها")}>
            <PlaceLinks places={guide.expertise} base="/sites" />
          </Section>
        )}
        <Section title={t("Reviews", "التقييمات")}>
          <Loaded from={reviews}>
            {(list) => (
              <>
                <RatingLine average={averageOf(list)} count={list.length} />
                <ReviewList reviews={list} onChange={reviews.reload} />
              </>
            )}
          </Loaded>
        </Section>
      </div>
    </Page>
  );
}
