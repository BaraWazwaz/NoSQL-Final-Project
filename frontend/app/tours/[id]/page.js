"use client";

import { useParams } from "next/navigation";
import { useBooking } from "@/components/booking";
import { PlaceLinks, SeatsLeft } from "@/components/cards";
import LoadPage from "@/components/load-page";
import MorePhotos from "@/components/more-photos";
import { useLanguage, useSession } from "@/components/providers";
import { RatingLine, ReviewList, averageOf } from "@/components/reviews";
import { ErrorNote, Loaded } from "@/components/states";
import { Button, PicturePage, Price, Section, Status, TextLink } from "@/components/ui";
import { formatDate, formatTime } from "@/util/format";
import { useApi, useNow } from "@/util/hooks";

export default function TourPage() {
  const { id } = useParams();
  const page = useApi(`/tours/${id}/details`);
  return <LoadPage from={page}>{(tour) => <Tour tour={tour} />}</LoadPage>;
}

function Tour({ tour }) {
  const { t, pick } = useLanguage();
  const reviews = useApi(`/reviews?target_id=${tour.id}`);
  const guide = <TextLink href={`/guides/${tour.guide.id}`}>{pick(tour.guide.name)}</TextLink>;
  return (
    <PicturePage
      photo={tour.photos[0]}
      id={tour.id}
      title={pick(tour.title)}
      note={
        <>
          {t("With", "مع")} {guide}
        </>
      }
    >
      <div className="mt-8 grid gap-x-16 gap-y-10 lg:grid-cols-[minmax(0,2fr)_minmax(20rem,1fr)]">
        <div className="contents min-w-0 flex-col gap-12 lg:flex">
          <div>
            <p className="max-w-prose text-lg">{pick(tour.description)}</p>
            <MorePhotos photos={tour.photos} id={tour.id} />
          </div>
          <Section title={tour.sites.length === 1 ? t("Site you will visit", "الموقع الذي ستزوره") : t("Sites you will visit", "المواقع التي ستزورها")}>
            <PlaceLinks places={tour.sites} base="/sites" />
          </Section>
          <Section title={t("Reviews", "التقييمات")} className="order-last">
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
        <BookingBox tour={tour} />
      </div>
    </PicturePage>
  );
}

function BookingBox({ tour }) {
  const { t, language } = useLanguage();
  const { account } = useSession();
  const { book, busy, error } = useBooking();
  const now = useNow(30000);
  const scheduled = tour.status === "SCHEDULED";
  const open = scheduled && Date.parse(tour.starts_at) > now;
  const sameDay = formatDate(tour.starts_at, language) === formatDate(tour.ends_at, language);
  const rows = [
    [t("Date", "التاريخ"), formatDate(tour.starts_at, language)],
    [t("Starts", "البداية"), formatTime(tour.starts_at, language)],
    [t("Ends", "النهاية"), `${sameDay ? "" : `${formatDate(tour.ends_at, language)}, `}${formatTime(tour.ends_at, language)}`],
  ];
  return (
    <aside className="self-start rounded-md border-[1.5px] border-ink p-6">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <p>
          <strong className="font-title text-3xl">
            <Price amount={tour.price_per_person} />
          </strong>{" "}
          <span className="text-soft">{t("per person", "للشخص")}</span>
        </p>
        {!scheduled && <Status value={tour.status} />}
      </div>
      <dl>
        {rows.map(([name, value]) => (
          <div key={name} className="flex justify-between gap-3 border-t border-line py-2.5">
            <dt className="text-soft">{name}</dt>
            <dd className="font-semibold">{value}</dd>
          </div>
        ))}
      </dl>
      <div className="border-t border-line pt-4">
        <div className="flex justify-between gap-3">
          {open && <SeatsLeft seats={tour.seats_left} />}
          <span className="text-soft">
            {t(`${tour.seats_taken} of ${tour.capacity} booked`, `حُجز ${tour.seats_taken} من ${tour.capacity}`)}
          </span>
        </div>
        <div aria-hidden="true" className="mt-2 h-3 overflow-hidden rounded-sm bg-olive-soft">
          <div className="h-full bg-brand" style={{ width: `${(tour.seats_taken / tour.capacity) * 100}%` }} />
        </div>
      </div>
      {tour.booked && (
        <div className="mt-5 rounded-md bg-olive-tint p-4">
          <p className="mb-1 font-semibold text-olive">{t("You have a seat on this tour", "لديك مقعد في هذه الجولة")}</p>
          <TextLink href="/bookings">{t("Open my bookings", "افتح حجوزاتي")}</TextLink>
        </div>
      )}
      {scheduled && !open && <p className="mt-5 text-soft">{t("Booking has closed: the tour is about to begin.", "أُغلق الحجز: الجولة على وشك أن تبدأ.")}</p>}
      {account.role === "VISITOR" && open && !tour.booked && (
        <>
          <Button className="mt-5 min-h-13 w-full text-lg" disabled={tour.seats_left === 0} busy={busy} onClick={() => book(`/tours/${tour.id}/bookings`)}>
            {tour.seats_left === 0 ? t("No seats left", "لا توجد مقاعد") : t("Book a seat", "احجز مقعدًا")}
          </Button>
          <ErrorNote error={error} className="mt-4" />
          <p className="mt-4 text-[0.9375rem] text-soft">
            {t(
              "Your seat is held for 20 minutes while you pay. Cancel at least 48 hours before the start for a full refund.",
              "نحجز مقعدك 20 دقيقة حتى تدفع. تسترد المبلغ كاملًا إذا ألغيت قبل البداية بـ48 ساعة على الأقل.",
            )}
          </p>
        </>
      )}
    </aside>
  );
}
