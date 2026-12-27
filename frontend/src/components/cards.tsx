"use client";

import Link from "next/link";
import { countArabic, formatDateTime } from "@/util/format";
import Photo, { Avatar } from "./photo";
import { useLanguage } from "./providers";
import { City, Price, Status } from "./ui";

export const Grid = ({ children }) => (
  <ul className="grid grid-cols-[repeat(auto-fill,minmax(min(100%,17rem),1fr))] gap-x-6 gap-y-8">{children}</ul>
);

/** A site or guesthouse of a list: { id, name, city, photo }. */
export function PlaceCard({ place, base }: { place?: any; base?: any }) {
  const { pick } = useLanguage();
  return (
    <li>
      <Link href={`${base}/${place.id}`} className="group block">
        <Photo photo={place.photo} id={place.id} className="aspect-3/2 w-full rounded-md" />
        <h3 className="mt-3 text-lg leading-snug font-semibold group-hover:underline">{pick(place.name)}</h3>
        <p className="text-soft">
          <City city={place.city} />
        </p>
      </Link>
    </li>
  );
}

export function SeatsLeft({ seats }: { seats?: any }) {
  const { t } = useLanguage();
  if (seats === 0) return <span className="font-semibold text-soft">{t("Full", "اكتمل العدد")}</span>;
  const arabic = `بقي ${countArabic(seats, ["مقعد واحد", "مقعدان", "مقاعد", "مقعدًا", "مقعد"])}`;
  return <span className="font-semibold text-olive">{t(seats === 1 ? "1 seat left" : `${seats} seats left`, arabic)}</span>;
}

/** A tour of a list. `href` changes where it leads (a guide opens the page that runs the tour); `own` leaves out the guide's name. */
export function TourCard({ tour, href = `/tours/${tour.id}`, own = false }) {
  const { pick, language, t } = useLanguage();
  return (
    <li>
      <Link href={href} className="group flex gap-4">
        <Photo photo={tour.photo} id={tour.id} className="size-28 shrink-0 rounded-md sm:size-32" />
        <span className="flex min-w-0 flex-1 flex-col">
          <h3 className="text-[1.0625rem] leading-snug font-semibold rtl:leading-relaxed group-hover:underline">{pick(tour.title)}</h3>
          <span className="text-[0.9375rem] text-soft">
            {formatDateTime(tour.starts_at, language)}
          </span>
          {!own && <span className="text-[0.9375rem] text-soft">{t(`With ${pick(tour.guide.name)}`, `مع ${pick(tour.guide.name)}`)}</span>}
          <span className="mt-auto flex flex-wrap items-center justify-between gap-x-3 pt-1 text-[0.9375rem]">
            <span className="font-semibold">
              <Price amount={tour.price_per_person} />
            </span>
            {tour.status === "SCHEDULED" ? <SeatsLeft seats={tour.seats_left} /> : <Status value={tour.status} />}
          </span>
        </span>
      </Link>
    </li>
  );
}

export const TourGrid = ({ children }) => (
  <ul className="grid grid-cols-[repeat(auto-fill,minmax(min(100%,20rem),1fr))] gap-8">{children}</ul>
);

export function GuideLink({ guide }: { guide?: any }) {
  const { pick } = useLanguage();
  return (
    <Link href={`/guides/${guide.id}`} className="group flex min-h-14 items-center gap-3">
      <Avatar person={guide} />
      <span className="font-semibold group-hover:underline">{pick(guide.name)}</span>
    </Link>
  );
}

/** Small links to nearby places: { id, name, preview }. */
export function PlaceLinks({ places, base }: { places?: any; base?: any }) {
  const { pick } = useLanguage();
  return (
    <ul className="grid grid-cols-[repeat(auto-fill,minmax(min(100%,16rem),1fr))] gap-4">
      {places.map((place) => (
        <li key={place.id}>
          <Link href={`${base}/${place.id}`} className="group flex items-center gap-4">
            <Photo photo={place.preview || place.photo} id={place.id} className="h-16 w-24 shrink-0 rounded-md" />
            <span className="font-semibold group-hover:underline">{pick(place.name)}</span>
          </Link>
        </li>
      ))}
    </ul>
  );
}
