"use client";

import { useState } from "react";
import { query } from "@/util/api";
import { formatDate } from "@/util/format";
import { useApi } from "@/util/hooks";
import { Field } from "./fields";
import { useLanguage } from "./providers";
import { RatingLine, ReviewList, averageOf } from "./reviews";
import { Empty, Loaded } from "./states";
import { Button, Page } from "./ui";

const STEP = 20;

/** Every review, newest first, for the desk (deletes), the analyst (reads the sentiment score) and the admin (both). */
export default function ReviewBoard() {
  const { t, pick, language } = useLanguage();
  const [target, setTarget] = useState("");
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
    [t("Tour", "جولة"), tours.data, (tour) => `${pick(tour.title)}, ${formatDate(tour.starts_at, language)}`],
  ];
  const names = new Map(kinds.flatMap(([kind, list, nameOf]) => (list || []).map((item) => [item.id, `${kind}: ${nameOf(item)}`])));

  return (
    <Page title={t("Reviews", "التقييمات")}>
      <Field
        className="mb-7 max-w-lg"
        label={t("About", "عن")}
        value={target}
        onChange={(event) => {
          setTarget(event.target.value);
          setShown(STEP);
        }}
        options={[{ value: "", label: t("Everything", "الكل") }, ...[...names].map(([value, label]) => ({ value, label }))]}
      />
      <Loaded from={reviews}>
        {(list) =>
          list.length ? (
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
            <Empty title={t("No reviews yet", "لا توجد تقييمات بعد")} />
          )
        }
      </Loaded>
    </Page>
  );
}
