"use client";

import { post } from "@/util/api";
import { formatDateTime, refundFor } from "@/util/format";
import { useAction, useApi, useNow } from "@/util/hooks";
import { Countdown } from "./booking";
import { BookingDates } from "./booking-rows";
import ConfirmButton from "./confirm";
import { useLanguage } from "./providers";
import { WriteReview } from "./reviews";
import { ErrorNote, Loaded } from "./states";
import { Button, Page, Price, Section, Status, TextLink } from "./ui";

const FREE_CANCEL_MS = 48 * 3600000;

/** One booking with the buttons its state allows. `staff` is the desk's view: full refunds and guest arrivals. */
export default function BookingDetails({ booking, onChange, staff = false }: { booking?: any; onChange?: (...args: any[]) => any; staff?: any }) {
  const { t, pick, language } = useLanguage();
  const now = useNow(30000);
  const pay = useAction();
  const arrive = useAction();
  const { listing, status } = booking;
  const isTour = listing.type === "TOUR";
  const listingUrl = `${!isTour ? "/guesthouses" : staff ? "/desk/tours" : "/tours"}/${listing.id}`;
  const freeUntil = Date.parse(booking.window_start) - FREE_CANCEL_MS;
  const started = Date.parse(booking.window_start) <= now;
  const active = status === "PENDING_PAYMENT" || status === "PAID";
  const refund = refundFor(booking, staff);

  const rows = [
    [t("When", "الموعد"), <BookingDates key="d" booking={booking} />],
    staff && [t("Visitor", "الزائر"), pick(booking.visitor.name)],
    [t("Total", "المجموع"), <Price key="p" amount={booking.total_invoice_ils} />],
    [t("Booked on", "تاريخ الحجز"), formatDateTime(booking.created_at, language)],
    booking.paid_at && [t("Paid on", "تاريخ الدفع"), formatDateTime(booking.paid_at, language)],
    booking.cancelled_at && [
      t("Cancelled on", "تاريخ الإلغاء"),
      formatDateTime(booking.cancelled_at, language),
    ],
    booking.paid_at && booking.refund_amount !== null && [t("Refund", "المبلغ المسترد"), <Price key="r" amount={booking.refund_amount} />],
    [t("Booking number", "رقم الحجز"), <bdi key="n" className="text-sm wrap-anywhere">{booking.id}</bdi>],
  ].filter(Boolean);

  return (
    <Page title={pick(listing.title)} note={<Status value={status} />}>
      <div className="flex max-w-3xl flex-col gap-10">
        {status === "PENDING_PAYMENT" && !staff && (
          <div className="rounded-md bg-brand-tint p-5">
            <Countdown until={booking.expires_at} onEnd={onChange} />
            <Button
              className="mt-4 flex min-h-13 w-full text-lg sm:w-auto sm:px-10"
              busy={pay.busy}
              onClick={() =>
                pay.run(async () => {
                  try {
                    await post(`/bookings/${booking.id}/pay`);
                  } finally {
                    onChange?.();
                  }
                })
              }
            >
              {t("Pay", "ادفع")} <Price amount={booking.total_invoice_ils} />
            </Button>
            <p className="mt-3 text-sm text-soft">{t("Payment is simulated: no money is taken.", "الدفع تجريبي: لن يُسحب أي مبلغ.")}</p>
            <ErrorNote error={pay.error} className="mt-4" />
          </div>
        )}
        {status === "EXPIRED" && !staff && (
          <div className="rounded-md border border-line p-5">
            <p className="mb-4">{t("The 20 minutes to pay ran out, so the booking was released.", "انتهت مهلة الدفع البالغة 20 دقيقة فأُلغي الحجز.")}</p>
            <Button href={listingUrl}>{t("Book again", "احجز من جديد")}</Button>
          </div>
        )}
        {!staff && (
          <div role="status" className="empty:hidden">
            {status === "PAID" && !started && (
              <div className="rounded-md bg-olive-tint p-5">
                <p className="font-semibold text-olive">{t("Your booking is confirmed", "تم تأكيد حجزك")}</p>
                <p className="mt-1">
                  {freeUntil > now
                    ? t(`Cancel before ${formatDateTime(freeUntil, language)} for a full refund.`, `تسترد المبلغ كاملًا إذا ألغيت قبل ${formatDateTime(freeUntil, language)}.`)
                    : t("It is too late to cancel for a refund.", "فات موعد الإلغاء مع استرداد المبلغ.")}
                </p>
              </div>
            )}
            {status === "CANCELLED" && (
              <div className="rounded-md border border-line p-5">
                <p className="mb-4 font-semibold">{t("This booking is cancelled", "تم إلغاء هذا الحجز")}</p>
                <Button href={listingUrl}>{t("Book again", "احجز من جديد")}</Button>
              </div>
            )}
          </div>
        )}
        <dl>
          {rows.map(([name, value]) => (
            <div key={name} className="flex flex-wrap justify-between gap-x-6 border-t border-line py-3 last:border-b">
              <dt className="text-soft">{name}</dt>
              <dd className="font-semibold">{value}</dd>
            </div>
          ))}
        </dl>
        <div className="flex flex-wrap items-center gap-3">
          <TextLink href={listingUrl} className="me-3">
            {isTour ? t("Open the tour", "افتح الجولة") : t("Open the guesthouse", "افتح بيت الضيافة")}
          </TextLink>
          {staff && status === "PAID" && !isTour && (
            <Button
              disabled={!started}
              busy={arrive.busy}
              onClick={() =>
                arrive.run(async () => {
                  await post(`/bookings/${booking.id}/attend`);
                  onChange?.();
                })
              }
            >
              {started ? t("Mark as arrived", "تسجيل الوصول") : t("Stay has not started", "لم تبدأ الإقامة")}
            </Button>
          )}
          {active && !started && (
            <ConfirmButton
              label={t("Cancel booking", "إلغاء الحجز")}
              title={t("Cancel this booking?", "إلغاء هذا الحجز؟")}
              confirmLabel={t("Cancel booking", "إلغاء الحجز")}
              onConfirm={async () => {
                await post(`/bookings/${booking.id}/cancel`);
                onChange?.();
              }}
            >
              {status === "PENDING_PAYMENT" ? (
                t("Nothing was paid, so there is nothing to refund.", "لم يُدفع شيء، فلا يوجد مبلغ لاسترداده.")
              ) : refund !== null ? (
                <>
                  {staff ? t("The visitor gets a full refund:", "يسترد الزائر المبلغ كاملًا:") : t("You get a full refund:", "تسترد المبلغ كاملًا:")}{" "}
                  <strong className="text-ink">
                    <Price amount={refund} />
                  </strong>
                </>
              ) : (
                t("It starts in less than 48 hours, so there is no refund.", "يبدأ خلال أقل من 48 ساعة، لذلك لا يُسترد أي مبلغ.")
              )}
            </ConfirmButton>
          )}
        </div>
        <ErrorNote error={arrive.error} />
        {status === "ATTENDED" && !staff && <Reviews booking={booking} />}
      </div>
    </Page>
  );
}

/** What this booking may review: a tour with its guide and sites, or the guesthouse. */
function Reviews({ booking }: { booking?: any }) {
  const { t } = useLanguage();
  const { type, id, title } = booking.listing;
  const tour = useApi(type === "TOUR" ? `/tours/${id}/details` : null);
  const row = (target) => <ReviewRow key={target.id} booking={booking} target={target} />;
  return (
    <Section title={t("Your reviews", "تقييماتك")}>
      <ul className="divide-y divide-line">
        {type === "TOUR" ? (
          <Loaded from={tour}>
            {({ guide, sites }) => [
              row({ type: "TOUR", id, title }),
              row({ type: "GUIDE", id: guide.id, title: guide.name }),
              ...sites.map((site) => row({ type: "SITE", id: site.id, title: site.name })),
            ]}
          </Loaded>
        ) : (
          row({ type: "GUESTHOUSE", id, title })
        )}
      </ul>
    </Section>
  );
}

function ReviewRow({ booking, target }: { booking?: any; target?: any }) {
  const reviews = useApi(`/reviews?target_id=${target.id}`);
  return (
    <li className="py-4">
      <Loaded from={reviews}>
        {(list) => (
          <WriteReview
            bookingId={booking.id}
            target={{ ...target, review: list.find((review) => review.booking_id === booking.id) }}
            onSaved={reviews.reload}
          />
        )}
      </Loaded>
    </li>
  );
}
