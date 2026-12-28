"use client";

import { post } from "@/util/api";
import { formatDate, formatDateTime, formatTime } from "@/util/format";
import { useApi, useNow } from "@/util/hooks";
import ConfirmButton from "./confirm";
import LoadPage from "./load-page";
import { Avatar } from "./photo";
import { useLanguage } from "./providers";
import { Loaded } from "./states";
import { Button, Page, Price, Section, Status, TextLink } from "./ui";

/** Tour day: who booked, who showed up, start, complete or cancel. The desk may mark attendance and cancel, not start. */
export default function RunTour({ id, desk = false }: { id?: any; desk?: any }) {
  const tour = useApi(`/tours/${id}`);
  const bookings = useApi(`/tours/${id}/bookings`);
  return (
    <LoadPage from={tour}>
      {(data) => (
        <Tour
          tour={data}
          bookings={bookings}
          desk={desk}
          onChange={() => {
            tour.reload();
            bookings.reload();
          }}
        />
      )}
    </LoadPage>
  );
}

function Tour({ tour, bookings, desk, onChange }: { tour?: any; bookings?: any; desk?: any; onChange?: (...args: any[]) => any }) {
  const { t, pick, language } = useLanguage();
  const open = tour.status === "SCHEDULED" || tour.status === "RUNNING";
  const list = bookings.data || [];
  const now = useNow(30000);
  // Marking a visitor present cannot be undone, so it waits for the day of the tour.
  const isDay = tour.status === "RUNNING" || formatDate(tour.starts_at, language) === formatDate(now, language) || Date.parse(tour.starts_at) < now;
  const present = list.filter((booking) => booking.status === "ATTENDED").length;
  const absent = list.filter((booking) => booking.status === "PAID").length;
  const move = (step) => async () => {
    await post(`/tours/${tour.id}/${step}`);
    onChange?.();
  };

  return (
    <Page
      title={pick(tour.title)}
      note={
        <span className="flex flex-wrap items-center gap-x-4 gap-y-1">
          <Status value={tour.status} />
          <span>
            {formatDateTime(tour.starts_at, language)} {t("to", "حتى")} {formatTime(tour.ends_at, language)}
          </span>
          <span>{t(`${tour.participants.length} of ${tour.capacity} seats booked`, `المقاعد المحجوزة: ${tour.participants.length} من ${tour.capacity}`)}</span>
          <TextLink href={`/tours/${tour.id}`}>{t("See the public page", "عرض صفحة الجولة")}</TextLink>
        </span>
      }
      actions={
        <>
          {!desk && tour.status === "SCHEDULED" && (
            <>
              <Button kind="outline" href={`/guide/tours/${tour.id}/edit`}>
                {t("Edit", "تعديل")}
              </Button>
              <ConfirmButton
                kind="main"
                disabled={!bookings.data}
                label={t("Start tour", "بدء الجولة")}
                title={t("Start this tour?", "بدء هذه الجولة؟")}
                confirmLabel={t("Start tour", "بدء الجولة")}
                onConfirm={move("start")}
              >
                {!isDay && (
                  <strong className="mb-2 block text-brand">
                    {t(`This tour is planned for ${formatDateTime(tour.starts_at, language)}, not today.`, `موعد هذه الجولة ${formatDateTime(tour.starts_at, language)} وليس اليوم.`)}
                  </strong>
                )}
                {t("Nobody can book or cancel once it has started.", "لا يمكن لأحد الحجز أو الإلغاء بعد بدء الجولة.")}{" "}
                {absent > 0 && t(`Paid but not marked present: ${absent}.`, `دفعوا ولم يُسجَّل حضورهم: ${absent}.`)}
              </ConfirmButton>
            </>
          )}
          {!desk && tour.status === "RUNNING" && (
            <ConfirmButton
              kind="main"
              disabled={!bookings.data}
              label={t("Complete tour", "إنهاء الجولة")}
              title={t("Complete this tour?", "إنهاء هذه الجولة؟")}
              confirmLabel={t("Complete tour", "إنهاء الجولة")}
              onConfirm={move("complete")}
            >
              {absent > 0
                ? t(
                    `Paid but not marked present: ${absent}. You cannot mark them after the tour is completed.`,
                    `دفعوا ولم يُسجَّل حضورهم: ${absent}. لا يمكن تسجيل حضورهم بعد إنهاء الجولة.`,
                  )
                : t("Attendance cannot change afterwards.", "لا يمكن تغيير الحضور بعد ذلك.")}
            </ConfirmButton>
          )}
        </>
      }
    >
      <Section title={t("Visitors", "الزوار")} className="max-w-3xl">
        <Loaded from={bookings}>
          {(rows) =>
            rows.length ? (
              <>
                <p role="status" className="mb-3 text-soft">
                  {isDay || !open
                    ? t(`Present: ${present} of ${present + absent}`, `الحاضرون: ${present} من ${present + absent}`)
                    : t("You can mark who is present on the day of the tour.", "يمكنك تسجيل الحضور في يوم الجولة.")}
                </p>
                <ul className="divide-y divide-line border-y border-line">
                  {[...rows.filter((b) => !isGone(b)), ...rows.filter(isGone)].map((booking) => (
                    <VisitorRow key={booking.id} booking={booking} canMark={open && isDay && booking.status === "PAID"} onChange={onChange} />
                  ))}
                </ul>
              </>
            ) : (
              <p className="text-soft">{t("Nobody has booked yet.", "لم يحجز أحد بعد.")}</p>
            )
          }
        </Loaded>
      </Section>
      {open && (
        <div className="mt-12 max-w-3xl border-t border-line pt-6">
          <ConfirmButton
            label={t("Cancel tour", "إلغاء الجولة")}
            title={t("Cancel this tour?", "إلغاء هذه الجولة؟")}
            confirmLabel={t("Cancel and refund everyone", "إلغاء وإعادة المبالغ للجميع")}
            onConfirm={move("cancel")}
          >
            {t(
              "Every booking is cancelled and everyone who paid is refunded in full. This cannot be undone.",
              "تُلغى كل الحجوزات ويسترد كل من دفع المبلغ كاملًا. لا يمكن التراجع عن ذلك.",
            )}
          </ConfirmButton>
        </div>
      )}
    </Page>
  );
}

const isGone = (booking) => booking.status === "CANCELLED" || booking.status === "EXPIRED";

function VisitorRow({ booking, canMark, onChange }: { booking?: any; canMark?: any; onChange?: (...args: any[]) => any }) {
  const { t, pick } = useLanguage();
  const name = pick(booking.visitor.name);
  return (
    <li className={`flex items-center gap-x-4 py-3 ${isGone(booking) ? "text-soft" : ""}`}>
      <Avatar person={booking.visitor} className="size-11 text-sm" />
      <span className="min-w-0 flex-1 font-semibold wrap-anywhere">{name}</span>
      <span className={`text-soft ${canMark ? "max-sm:hidden" : ""}`}>
        <Price amount={booking.total_invoice_ils} />
      </span>
      <span className={canMark ? "max-sm:hidden" : ""}>
        <Status value={booking.status} />
      </span>
      {canMark && (
        <ConfirmButton
          kind="outline"
          label={t("Mark present", "تسجيل الحضور")}
          title={t(`Mark ${name} present?`, `تسجيل حضور ${name}؟`)}
          confirmLabel={t("Mark present", "تسجيل الحضور")}
          onConfirm={async () => {
            await post(`/bookings/${booking.id}/attend`);
            onChange?.();
          }}
        >
          {t("This cannot be undone.", "لا يمكن التراجع عن ذلك.")}
        </ConfirmButton>
      )}
    </li>
  );
}
