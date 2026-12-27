"use client";

import { useState } from "react";
import { patch, post, remove } from "@/util/api";
import { countArabic, formatDate, formatNumber } from "@/util/format";
import { Form, Field } from "./fields";
import ConfirmButton from "./confirm";
import Icon from "./icon";
import { Avatar } from "./photo";
import { useLanguage, useSession } from "./providers";
import { Button, Stars, Status } from "./ui";

export const averageOf = (reviews) =>
  reviews.length ? reviews.reduce((sum, review) => sum + review.rating, 0) / reviews.length : null;

/** "4 reviews" */
export function ReviewCount({ count }: { count?: any }) {
  const { t } = useLanguage();
  return t(count === 1 ? "1 review" : `${count} reviews`, countArabic(count, ["تقييم واحد", "تقييمان", "تقييمات", "تقييمًا", "تقييم"]));
}

export function RatingLine({ average, count }: { average?: any; count?: any }) {
  const { t, language } = useLanguage();
  if (!count) return <p className="text-soft">{t("No reviews yet", "لا توجد تقييمات بعد")}</p>;
  return (
    <p className="flex flex-wrap items-center gap-2">
      <Stars rating={average} />
      <strong>{formatNumber(Math.round(average * 10) / 10, language)}</strong>
      <span className="text-soft">
        <ReviewCount count={count} />
      </span>
    </p>
  );
}

/** Reviews, newest first. Authors can edit or delete their own; the desk can delete any. `titleOf` names what each is about. */
export function ReviewList({ reviews, onChange, titleOf }: { reviews?: any; onChange?: (...args: any[]) => any; titleOf?: any }) {
  return (
    <ul className="divide-y divide-line">
      {reviews.map((review) => (
        <ReviewItem key={review.id} review={review} onChange={onChange} title={titleOf?.(review)} />
      ))}
    </ul>
  );
}

function ReviewItem({ review, onChange, title }: { review?: any; onChange?: (...args: any[]) => any; title?: any }) {
  const { pick, language, t } = useLanguage();
  const { account } = useSession();
  const [editing, setEditing] = useState(false);
  const own = review.commentor.id === account.id;
  const staff = account.role === "DESK" || account.role === "ADMIN";
  const sees = account.role === "ANALYST" || account.role === "ADMIN";

  return (
    <li className="flex flex-wrap gap-x-4 gap-y-3 py-5 sm:flex-nowrap">
      <Avatar person={review.commentor} className="size-11 text-sm" />
      <div className="min-w-0 flex-1">
        <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
          <span className="font-semibold">{pick(review.commentor.name)}</span>
          <Stars rating={review.rating} className="size-4" />
          <span className="text-sm text-soft">
            {formatDate(review.created_at, language)}
            {review.edited_at && ` (${t("edited", "تم تعديله")})`}
          </span>
          {(sees || staff) && <Status value={review.sentiment} />}
          {sees && review.sentiment_score != null && (
            <span className="text-sm text-soft">
              {t("Sentiment", "الانطباع")} <bdi dir="ltr">{review.sentiment_score.toFixed(2)}</bdi> 
              ({t("from", "من")} <bdi dir="ltr">-1</bdi> {t("to", "إلى")} 1)
            </span>
          )}
        </div>
        {title && <p className="mt-1 text-sm text-soft">{title}</p>}
        {editing ? (
          <div className="mt-3">
            <ReviewForm
              review={review}
              onSend={async (fields) => {
                await patch(`/reviews/${review.id}`, fields);
                setEditing(false);
                onChange?.();
              }}
              onClose={() => setEditing(false)}
            />
          </div>
        ) : (
          <p className="mt-1.5 max-w-prose wrap-anywhere">
            <bdi lang={review.lang}>{review.text}</bdi>
          </p>
        )}
      </div>
      {onChange && !editing && (own || staff) && (
        <div className="flex w-full shrink-0 items-start gap-3 ps-15 sm:w-auto sm:ps-0">
          {own && (
            <Button kind="outline" onClick={() => setEditing(true)}>
              {t("Edit", "تعديل")}
            </Button>
          )}
          <ConfirmButton
            label={t("Delete", "حذف")}
            title={t("Delete this review?", "حذف هذا التقييم؟")}
            confirmLabel={t("Delete review", "حذف التقييم")}
            onConfirm={async () => {
              await remove(`/reviews/${review.id}`);
              onChange();
            }}
          >
            <span className="mb-3 block text-ink">
              {pick(review.commentor.name)}: <bdi className="wrap-anywhere">{review.text}</bdi>
            </span>
            {t("This cannot be undone.", "لا يمكن التراجع عن ذلك.")}
          </ConfirmButton>
        </div>
      )}
    </li>
  );
}

function ReviewForm({ review, onSend, onClose }: { review?: any; onSend?: (...args: any[]) => any; onClose?: (...args: any[]) => any }) {
  const { t } = useLanguage();
  const [rating, setRating] = useState(review?.rating || 0);
  return (
    <Form
      focusFirst
      submitLabel={review ? t("Save", "حفظ") : t("Send review", "إرسال التقييم")}
      onSend={(fields) => onSend?.({ rating, text: fields.text })}
      extra={
        <Button kind="outline" data-leave onClick={onClose}>
          {t("Go back", "رجوع")}
        </Button>
      }
    >
      <fieldset>
        <legend className="font-semibold">{t("Your rating", "تقييمك")}</legend>
        <div className="flex text-brand">
          {[1, 2, 3, 4, 5].map((n) => (
            <label key={n} className="grid size-11 cursor-pointer place-items-center has-focus-visible:outline-3 has-focus-visible:outline-focus">
              <input type="radio" name="stars" required checked={rating === n} onChange={() => setRating(n)} className="sr-only" />
              <span className="sr-only">{t(`${n} out of 5`, `${n} من 5`)}</span>
              <Icon name={n <= rating ? "starFull" : "star"} className="size-8" />
            </label>
          ))}
        </div>
      </fieldset>
      <Field label={t("Your review", "رأيك")} name="text" rows={4} minLength={3} maxLength={4000} required defaultValue={review?.text} dir="auto" />
    </Form>
  );
}

/** After attending: one row per thing the booking lets the visitor review. */
export function WriteReview({ bookingId, target, onSaved }: { bookingId?: any; target?: any; onSaved?: (...args: any[]) => any }) {
  const { t, pick } = useLanguage();
  const [open, setOpen] = useState(false);
  const names = {
    TOUR: t("Tour", "الجولة"),
    GUIDE: t("Guide", "المرشد"),
    SITE: t("Site", "الموقع"),
    GUESTHOUSE: t("Guesthouse", "بيت الضيافة"),
  };
  return (
    <>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-sm text-soft">{names[target.type]}</p>
          <p className="font-semibold">{pick(target.title)}</p>
        </div>
        {!target.review && !open && <Button onClick={() => setOpen(true)}>{t("Write a review", "اكتب تقييمًا")}</Button>}
      </div>
      {target.review && <ReviewList reviews={[target.review]} onChange={onSaved} />}
      {open && !target.review && (
        <div className="mt-4">
          <ReviewForm
            onSend={async ({ rating, text }) => {
              await post("/reviews", {
                booking_id: bookingId,
                target_type: target.type,
                target_id: target.id,
                rating,
                text,
                lang: /[\u0600-\u06ff]/.test(text) ? "ar" : "en",
              });
              setOpen(false);
              onSaved?.();
            }}
            onClose={() => setOpen(false)}
          />
        </div>
      )}
    </>
  );
}
