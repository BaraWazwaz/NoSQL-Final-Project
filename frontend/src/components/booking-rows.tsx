"use client";

import Link from "next/link";
import { formatDateTime, formatNight } from "@/util/format";
import Photo from "./photo";
import { useLanguage } from "./providers";
import { Price, Status } from "./ui";

/** When a booking takes place: a day and hour for a tour, two dates for a stay. */
export function BookingDates({ booking }: { booking?: any }) {
  const { language, t } = useLanguage();
  const { window_start: start, window_end: end, listing } = booking;
  if (listing.type === "TOUR") return formatDateTime(start, language);
  return t(`${formatNight(start, language)} to ${formatNight(end, language)}`, `من ${formatNight(start, language)} إلى ${formatNight(end, language)}`);
}

/** Bookings as rows that open one booking. The desk also sees who booked. */
export default function BookingRows({ bookings, base, showVisitor = false }: { bookings?: any; base?: any; showVisitor?: any }) {
  const { pick } = useLanguage();
  return (
    <ul className="divide-y divide-line border-y border-line">
      {bookings.map((booking) => (
        <li key={booking.id}>
          <Link href={`${base}/${booking.id}`} className="group flex items-center gap-4 py-4">
            <Photo id={booking.listing.id} className="h-16 w-24 shrink-0 rounded-md max-sm:hidden" />
            <span className="min-w-0 flex-1">
              <span className="block font-title font-semibold group-hover:underline">{pick(showVisitor ? booking.visitor.name : booking.listing.title)}</span>
              {showVisitor && <span className="block">{pick(booking.listing.title)}</span>}
              <span className="block text-[0.9375rem] text-soft">
                <BookingDates booking={booking} />
              </span>
            </span>
            <span className="flex shrink-0 flex-col items-end gap-1">
              <span className="font-semibold">
                <Price amount={booking.total_invoice_ils} />
              </span>
              <Status value={booking.status} />
            </span>
          </Link>
        </li>
      ))}
    </ul>
  );
}
