"use client";

import { useRef, useState } from "react";
import { useParams } from "next/navigation";
import { useBooking } from "@/components/booking";
import { PlaceLinks } from "@/components/cards";
import { Field } from "@/components/fields";
import LoadPage from "@/components/load-page";
import MorePhotos from "@/components/more-photos";
import Photo from "@/components/photo";
import { useLanguage, useSession } from "@/components/providers";
import { RatingLine, ReviewList, averageOf } from "@/components/reviews";
import { ErrorNote, Loaded } from "@/components/states";
import { Button, City, PicturePage, Price, Section } from "@/components/ui";
import { countArabic, directionsUrl, formatNight, isFree, nightsBetween } from "@/util/format";
import { useApi } from "@/util/hooks";

// Stays start at 14:00 and end at 11:00 (UTC); the API counts whole nights between the two dates.
const ARRIVAL_HOUR = "T14:00:00Z";
const DEPARTURE_HOUR = "T11:00:00Z";

const dayAfter = (date) => new Date((Date.parse(date) || Date.now()) + 86400000).toISOString().slice(0, 10);

export default function GuesthousePage() {
  const { id } = useParams();
  const page = useApi(`/guesthouses/${id}/details`);
  return <LoadPage from={page}>{(house) => <Guesthouse house={house} />}</LoadPage>;
}

function Guesthouse({ house }: { house?: any }) {
  const { t, pick } = useLanguage();
  const reviews = useApi(`/reviews?target_id=${house.id}`);
  const rating = reviews.data?.length > 0 && <RatingLine average={averageOf(reviews.data)} count={reviews.data.length} />;
  return (
    <PicturePage photo={house.photos[0]} id={house.id} title={pick(house.name)} note={
        <>
          <City city={house.city} />
          {rating}
        </>
      }>
      <div className="mt-8 grid gap-x-16 gap-y-12 lg:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
        <div className="flex min-w-0 flex-col gap-12">
          <div>
            <p className="max-w-prose text-lg">{pick(house.description)}</p>
            <MorePhotos photos={house.photos} id={house.id} />
          </div>
          <Rooms house={house} />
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
        <aside className="flex min-w-0 flex-col gap-10">
          {house.services.length > 0 && (
            <Section title={t("Services", "الخدمات")}>
              <ul className="list-disc ps-5 marker:text-brand">
                {house.services.map((service, i) => (
                  <li key={i} className="py-0.5">
                    {pick(service)}
                  </li>
                ))}
              </ul>
            </Section>
          )}
          <Section title={t("Contact", "التواصل")}>
            <ul className="flex flex-col gap-3">
              {house.contacts.map((contact, i) => (
                <li key={i}>
                  <span className="block text-sm text-soft">{pick(contact.line_name)}</span>
                  <ContactLink contact={contact} />
                </li>
              ))}
            </ul>
            <Button kind="outline" className="mt-5" href={directionsUrl(house.location)} target="_blank" rel="noreferrer">
              {t("Directions on the map", "الاتجاهات على الخريطة")}
            </Button>
          </Section>
          {house.nearby_sites.length > 0 && (
            <Section title={t("Nearby sites", "مواقع قريبة")}>
              <PlaceLinks places={house.nearby_sites} base="/sites" />
            </Section>
          )}
          {house.nearby_guesthouses.length > 0 && (
            <Section title={t("Nearby guesthouses", "بيوت ضيافة قريبة")}>
              <PlaceLinks places={house.nearby_guesthouses} base="/guesthouses" />
            </Section>
          )}
        </aside>
      </div>
    </PicturePage>
  );
}

function ContactLink({ contact }: { contact?: any }) {
  const { contact_method: method, contact_address: address } = contact;
  const digits = address.replace(/[^\d+]/g, "");
  const href =
    { PHONE: `tel:${digits}`, WHATSAPP: `https://wa.me/${digits.replace("+", "")}`, EMAIL: `mailto:${address}` }[method] || address;
  return (
    <a href={href} className="font-semibold text-brand underline underline-offset-4 wrap-anywhere">
      <bdi dir="ltr">{address}</bdi>
    </a>
  );
}

function Rooms({ house }: { house?: any }) {
  const { t } = useLanguage();
  const { account } = useSession();
  const [today] = useState(() => new Date().toISOString().slice(0, 10));
  const [arrival, setArrival] = useState("");
  const [departure, setDeparture] = useState("");
  const [asked, setAsked] = useState(null); // the room whose button was pressed
  const arrivalBox = useRef<HTMLInputElement>(null);
  const departureBox = useRef<HTMLInputElement>(null);
  const booking = useBooking();
  const visitor = account.role === "VISITOR";
  const nights = nightsBetween(arrival, departure);

  return (
    <Section title={t("Rooms", "الغرف")}>
      {visitor && house.rooms.length > 0 && (
        <div className="mb-6 rounded-md bg-olive-tint p-5">
          <div className="grid gap-4 sm:grid-cols-2">
            <Field
              type="date"
              ref={arrivalBox}
              label={t("Arrival", "الوصول")}
              min={dayAfter(today)}
              value={arrival}
              onChange={(event) => {
                setArrival(event.target.value);
                if (departure && departure <= event.target.value) setDeparture("");
              }}
            />
            <Field
              type="date"
              ref={departureBox}
              label={t("Departure", "المغادرة")}
              min={dayAfter(arrival || dayAfter(today))}
              value={departure}
              onChange={(event) => setDeparture(event.target.value)}
            />
          </div>
          {nights < 1 && <p className="mt-3 font-semibold">{t("Choose both dates to see the total and book.", "اختر التاريخين لترى المجموع وتحجز.")}</p>}
          <p className="mt-3 text-[0.9375rem] text-soft">
            {t(
              "Your room is held for 20 minutes while you pay. Cancel at least 48 hours before arrival for a full refund.",
              "نحتفظ بغرفتك لمدة 20 دقيقة حتى تدفع. تسترد المبلغ كاملًا إذا ألغيت قبل الوصول بـ48 ساعة على الأقل.",
            )}
          </p>
        </div>
      )}
      {house.rooms.length === 0 && <p className="text-soft">{t("No rooms yet.", "لا توجد غرف بعد.")}</p>}
      <ul className="divide-y divide-line">
        {house.rooms.map((room) => (
          <RoomRow
            key={room.id}
            room={room}
            today={today}
            nights={nights}
            free={nights > 0 && isFree(room, arrival, departure)}
            busy={booking.busy && asked === room.id}
            error={asked === room.id ? booking.error : null}
            onBook={
              !visitor
                ? undefined
                :
              (() => {
                if (nights < 1) return (arrival ? departureBox : arrivalBox).current?.focus();
                if (booking.busy) return;
                setAsked(room.id);
                booking.book(
                  `/guesthouses/${house.id}/rooms/${room.id}/bookings?arrival=${arrival}${ARRIVAL_HOUR}&departure=${departure}${DEPARTURE_HOUR}`,
                );
              })
            }
          />
        ))}
      </ul>
    </Section>
  );
}

function RoomRow({ room, today, nights, free, busy, error, onBook }: { room?: any; today?: any; nights?: any; free?: any; busy?: any; error?: any; onBook?: (...args: any[]) => any }) {
  const { t, pick, language } = useLanguage();
  const ranges = room.available_dates.filter(({ end }) => end.slice(0, 10) >= today);
  const sleeps = room.persons_per_room;
  return (
    <li className="flex flex-wrap items-center gap-x-5 gap-y-3 py-5">
      <Photo photo={room.photos[0]} id="room" className="h-20 w-30 shrink-0 rounded-md" />
      <div className="min-w-44 flex-1">
        <h3 className="text-lg font-semibold">{pick(room.name)}</h3>
        <p className="text-soft">
          {t(sleeps === 1 ? "For 1 person" : `For ${sleeps} people`, `ل${countArabic(sleeps, ["شخص واحد", "شخصين", "أشخاص", "شخصًا", "شخص"])}`)}
        </p>
        <p className="text-sm text-soft">
          {ranges.map(({ start, end }) => {
            const first = formatNight(start.slice(0, 10) < today ? today : start, language);
            const last = formatNight(end, language);
            return (
              <span key={start} className="block">
                {t(`Available ${first} to ${last}`, `متاحة من ${first} إلى ${last}`)}
              </span>
            );
          })}
          {ranges.length === 0 && t("No nights available", "لا توجد ليالٍ متاحة")}
        </p>
      </div>
      <div className="flex w-full items-center justify-between gap-5 sm:w-auto">
        <div className="sm:text-end">
          <p className="text-lg font-semibold">
            <Price amount={nights > 0 ? nights * room.price_per_night : room.price_per_night} />
          </p>
          <p className="text-sm text-soft">
            {nights > 0
              ? t(nights === 1 ? "for 1 night" : `for ${nights} nights`, `ل${countArabic(nights, ["ليلة واحدة", "ليلتين", "ليالٍ", "ليلة", "ليلة"])}`)
              : t("per night", "لليلة")}
          </p>
        </div>
        {onBook && (
          <Button kind={nights > 0 ? "main" : "outline"} disabled={nights > 0 && !free} busy={busy} onClick={onBook}>
            {nights < 1 ? t("Choose dates", "اختر التاريخين") : free ? t("Book", "احجز") : t("Not available", "غير متاحة")}
          </Button>
        )}
      </div>
      <ErrorNote error={error} className="w-full" />
    </li>
  );
}
