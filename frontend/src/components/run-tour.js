"use client";

import { post } from "@/util/api";
import { formatDateTime, formatTime } from "@/util/format";
import { useAction, useApi } from "@/util/hooks";
import ConfirmButton from "./confirm";
import LoadPage from "./load-page";
import { Avatar } from "./photo";
import { useLanguage } from "./providers";
import { ErrorNote, Loaded } from "./states";
import { Button, Page, Price, Section, Status, TextLink } from "./ui";

/** Tour day: who booked, who showed up, start, complete or cancel. The desk may mark attendance and cancel, not start. */
export default function RunTour({ id, desk = false }) {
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

function Tour({ tour, bookings, desk, onChange }) {
  const { t, pick, language } = useLanguage();
  const seats = tour.participants.length;
  const open = tour.status === "SCHEDULED" || tour.status === "RUNNING";
  const list = bookings.data || [];
  const absent = list.filter((booking) => booking.status === "PAID").length;
  const move = (step) => async () => {
    await post(`/tours/${tour.id}/${step}`);
    onChange();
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
          <span>{t(`${seats} of ${tour.capacity} seats booked`, `المقاعد المحجوزة: ${seats} من ${tour.capacity}`)}</span>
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
                label={t("Start tour", "بدء الجولة")}
                title={t("Start this tour?", "بدء هذه الجولة؟")}
                confirmLabel={t("Start tour", "بدء الجولة")}
                onConfirm={move("start")}
              >
                {t("Nobody can book or cancel once it has started.", "لا يمكن لأحد الحجز أو الإلغاء بعد بدء الجولة.")}{" "}
                {absent > 0 && t(`Paid but not marked present: ${absent}.`, `دفعوا ولم يُسجَّل حضورهم: ${absent}.`)}
              </ConfirmButton>
            </>
          )}
          {!desk && tour.status === "RUNNING" && (
            <ConfirmButton
              kind="main"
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
          {open && (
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
          )}
        </>
      }
    >
      <Section title={t("Visitors", "الزوار")} className="max-w-3xl">
        <Loaded from={bookings}>
          {(rows) =>
            rows.length ? (
              <ul className="divide-y divide-line border-y border-line">
                {rows.map((booking) => (
                  <VisitorRow key={booking.id} booking={booking} canMark={open && booking.status === "PAID"} onChange={onChange} />
                ))}
              </ul>
            ) : (
              <p className="text-soft">{t("Nobody has booked yet.", "لم يحجز أحد بعد.")}</p>
            )
          }
        </Loaded>
      </Section>
    </Page>
  );
}

function VisitorRow({ booking, canMark, onChange }) {
  const { t, pick } = useLanguage();
  const mark = useAction();
  return (
    <li className="py-3">
      <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
        <Avatar person={booking.visitor} className="size-11 text-sm" />
        <span className="min-w-32 flex-1 font-semibold">{pick(booking.visitor.name)}</span>
        <span className="text-soft">
          <Price amount={booking.total_invoice_ils} />
        </span>
        <Status value={booking.status} />
        {canMark && (
          <Button
            kind="outline"
            busy={mark.busy}
            onClick={() =>
              mark.run(async () => {
                await post(`/bookings/${booking.id}/attend`);
                onChange();
              })
            }
          >
            {t("Mark present", "سجّل الحضور")}
          </Button>
        )}
      </div>
      <ErrorNote error={mark.error} className="mt-3" />
    </li>
  );
}
