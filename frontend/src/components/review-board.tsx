"use client";

import { useState } from "react";
import { query } from "@/util/api";
import { withDate } from "@/util/format";
import { useApi } from "@/util/hooks";
import { Field } from "./fields";
import { useLanguage } from "./providers";
import { RatingLine, ReviewList, averageOf } from "./reviews";
import { Empty, Loaded } from "./states";
import { Button, Page, useStatusName } from "./ui";

const STEP = 20;

/** Every review, newest first, for the desk (deletes), the analyst (reads the sentiment score) and the admin (both). */
export default function ReviewBoard() {
  const { t, pick, language } = useLanguage();
  const nameOfFeeling = useStatusName();
  const [target, setTarget] = useState("");
  const [feeling, setFeeling] = useState("");
  const [shown, setShown] = useState(STEP);
  const reviews = useApi(`/reviews${query({ target_id: target })}`);
  const sites = useApi("/sites");
  const houses = useApi("/guesthouses");
  const guides = useApi("/guides");
  const tours = useApi("/tours");

  const kinds = [
    [t("Site", "موقع"), sites.data, (place) => pick(place.name)],
    [t("Guesthouse", "بيت ضيافة"), houses.data, (place) => pick(place.name)],
    [t("Guide", "مرشد"), guides.data, (guide) => pick(guide.name)],
    [t("Tour", "جولة"), tours.data, (tour) => withDate(pick(tour.title), tour.starts_at, language)],
  ];
  const names = new Map(kinds.flatMap(([kind, list, nameOf]) => (list || []).map((item) => [item.id, `${kind}: ${nameOf(item)}`])));

  return (
    <Page title={t("Reviews", "التقييمات")}>
      <div className="mb-7 grid max-w-3xl gap-4 sm:grid-cols-2">
        <Field
          label={t("Reviews about", "تقييمات عن")}
          value={target}
          onChange={(event) => {
            setTarget(event.target.value);
            setShown(STEP);
          }}
          options={[
            { value: "", label: t("All", "الكل") },
            ...kinds.map(([kind, list, nameOf]) => ({ label: kind, options: (list || []).map((item) => ({ value: item.id, label: nameOf(item) })) })),
          ]}
        />
        <Field
          label={t("Sentiment", "الانطباع")}
          value={feeling}
          onChange={(event) => {
            setFeeling(event.target.value);
            setShown(STEP);
          }}
          options={[{ value: "", label: t("All", "الكل") }, ...["POSITIVE", "NEUTRAL", "NEGATIVE"].map((value) => ({ value, label: nameOfFeeling(value) }))]}
        />
      </div>
      <Loaded from={reviews}>
        {(all) => {
          const list = feeling ? all.filter((review) => review.sentiment === feeling) : all;
          return list.length ? (
            <div className="max-w-3xl">
              <RatingLine average={averageOf(list)} count={list.length} />
              <ReviewList reviews={list.slice(0, shown)} onChange={reviews.reload} titleOf={(review) => names.get(review.target_id)} />
              {shown < list.length && (
                <Button kind="outline" onClick={() => setShown(shown + STEP)}>
                  {t("Show more", "عرض المزيد")}
                </Button>
              )}
            </div>
          ) : (
            <Empty title={feeling ? t("No reviews match", "لا توجد تقييمات مطابقة") : t("No reviews yet", "لا توجد تقييمات بعد")} />
          );
        }}
      </Loaded>
    </Page>
  );
}
