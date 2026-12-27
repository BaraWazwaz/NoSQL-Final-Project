"use client";

import { useParams } from "next/navigation";
import { GuideLink, PlaceLinks, TourCard, TourGrid } from "@/components/cards";
import { useLanguage } from "@/components/providers";
import { RatingLine, ReviewList } from "@/components/reviews";
import { Button, City, PicturePage, Section } from "@/components/ui";
import LoadPage from "@/components/load-page";
import MorePhotos from "@/components/more-photos";
import { directionsUrl } from "@/util/format";
import { useApi } from "@/util/hooks";

export default function SitePage() {
  const { id } = useParams();
  const page = useApi(`/sites/${id}/details`);
  return <LoadPage from={page}>{(data) => <SiteDetails {...data} />}</LoadPage>;
}

function SiteDetails({ site, guides, upcoming_tours: tours, reviews, rating }: { site?: any; guides?: any; upcoming_tours?: any; reviews?: any; rating?: any }) {
  const { t, pick } = useLanguage();
  return (
    <PicturePage photo={site.photos[0]} id={site.id} title={pick(site.name)} note={
        <>
          <City city={site.city} />
          {rating.count > 0 && <RatingLine {...rating} />}
        </>
      }>
      <div className="mt-8 grid gap-x-16 gap-y-12 lg:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
        <div className="flex min-w-0 flex-col gap-12">
          <div>
            <p className="max-w-prose text-lg">{pick(site.description)}</p>
            <Button kind="outline" className="mt-5" href={directionsUrl(site.location)} target="_blank" rel="noreferrer">
              {t("Directions on the map", "الاتجاهات على الخريطة")}
            </Button>
            <MorePhotos photos={site.photos} id={site.id} />
          </div>
          <Section title={t("Upcoming tours", "الجولات القادمة")}>
            {tours.length ? (
              <TourGrid>
                {tours.map((tour) => (
                  <TourCard key={tour.id} tour={tour} />
                ))}
              </TourGrid>
            ) : (
              <p className="text-soft">{t("No tours are planned here yet.", "لا توجد جولات قادمة إلى هذا الموقع بعد.")}</p>
            )}
          </Section>
          <Section title={t("Reviews", "التقييمات")}>
            <RatingLine {...rating} />
            <ReviewList reviews={reviews} />
          </Section>
        </div>
        <aside className="flex min-w-0 flex-col gap-10">
          {guides.length > 0 && (
            <Section title={t("Guides who know it", "مرشدون يعرفونه")}>
              {guides.map((guide) => (
                <GuideLink key={guide.id} guide={guide} />
              ))}
            </Section>
          )}
          {site.nearby_sites.length > 0 && (
            <Section title={t("Nearby sites", "مواقع قريبة")}>
              <PlaceLinks places={site.nearby_sites} base="/sites" />
            </Section>
          )}
          {site.nearby_guesthouses.length > 0 && (
            <Section title={t("Nearby guesthouses", "بيوت ضيافة قريبة")}>
              <PlaceLinks places={site.nearby_guesthouses} base="/guesthouses" />
            </Section>
          )}
        </aside>
      </div>
    </PicturePage>
  );
}
