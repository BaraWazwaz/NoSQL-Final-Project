"use client";

import { useState } from "react";
import { query } from "@/util/api";
import { dayEdge, withDate } from "@/util/format";
import { useApi } from "@/util/hooks";
import { Field } from "./fields";
import { useLanguage } from "./providers";
import { RatingLine, ReviewList, averageOf } from "./reviews";
import ShowMore from "./show-more";
import { Empty, Loaded } from "./states";
import { Page, useStatusName } from "./ui";

/** Every review, newest first, for the desk (deletes), the analyst (reads the sentiment score) and the admin (both).
 * The server filters by one of the kind, the one target and the sentiment, and by the dates written; the other filters and the words are applied here. */
export default function ReviewBoard() {
  const { t, pick, language } = useLanguage();
  const nameOfFeeling = useStatusName();
  const [kind, setKind] = useState("");
  const [target, setTarget] = useState("");
  const [feeling, setFeeling] = useState("");
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [rating, setRating] = useState("");
  const [words, setWords] = useState("");
  const lists = { SITE: useApi("/sites"), GUESTHOUSE: useApi("/guesthouses"), GUIDE: useApi("/guides"), TOUR: useApi("/tours") };
  const targets = lists[kind]?.data;
  const kindNames = { SITE: t("Site", "موقع"), GUESTHOUSE: t("Guesthouse", "بيت ضيافة"), GUIDE: t("Guide", "مرشد"), TOUR: t("Tour", "جولة") };
  const nameOfTarget = (item) => (item.title ? withDate(pick(item.title), item.starts_at, language) : pick(item.name));

  // Only one of these goes to the server; the rest is checked below.
  const server = target ? { target_id: target } : feeling ? { sentiment: feeling } : kind ? { target_type: kind } : {};
  const reviews = useApi(`/reviews${query({ ...server, from_date: dayEdge(from), to_date: dayEdge(to, true) })}`);
  const wanted = words.trim().toLowerCase();
  const fits = (review) =>
    (!kind || review.target_type === kind) &&
    (!feeling || review.sentiment === feeling) &&
    (!rating || review.rating === Number(rating)) &&
    (!wanted || review.text?.toLowerCase().includes(wanted) || review.commentor.name.en?.toLowerCase().includes(wanted) || review.commentor.name.ar?.includes(wanted));
  const names = new Map(Object.entries(lists).flatMap(([type, list]) => (list.data || []).map((item) => [item.id, `${kindNames[type]}: ${nameOfTarget(item)}`])));

  return (
    <Page title={t("Reviews", "التقييمات")}>
      <div className="mb-7 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Field
          className="sm:col-span-2 lg:col-span-4"
          type="search"
          label={t("Words in the review or the reviewer's name", "كلمات في التقييم أو اسم صاحبه")}
          maxLength={80}
          value={words}
          onChange={(event) => setWords(event.target.value)}
        />
        <Field
          label={t("Reviews about", "تقييمات عن")}
          value={kind}
          onChange={(event) => {
            setKind(event.target.value);
            setTarget("");
          }}
          options={[
            { value: "", label: t("Everything", "كل شيء") },
            { value: "TOUR", label: t("Tours", "الجولات") },
            { value: "SITE", label: t("Sites", "المواقع") },
            { value: "GUESTHOUSE", label: t("Guesthouses", "بيوت الضيافة") },
            { value: "GUIDE", label: t("Guides", "المرشدون") },
          ]}
        />
        {kind ? (
          <Field
            label={t("Which one", "أيّها")}
            value={target}
            onChange={(event) => setTarget(event.target.value)}
            options={[{ value: "", label: t("All of them", "كلها") }, ...(targets || []).map((item) => ({ value: item.id, label: nameOfTarget(item) }))]}
          />
        ) : (
          <div className="max-sm:hidden" />
        )}
        <Field
          label={t("Sentiment", "الانطباع")}
          value={feeling}
          onChange={(event) => setFeeling(event.target.value)}
          options={[{ value: "", label: t("All", "الكل") }, ...["POSITIVE", "NEUTRAL", "NEGATIVE"].map((value) => ({ value, label: nameOfFeeling(value) }))]}
        />
        <Field
          label={t("Rating", "التقييم")}
          value={rating}
          onChange={(event) => setRating(event.target.value)}
          options={[{ value: "", label: t("Any", "أي") }, ...[5, 4, 3, 2, 1].map((value) => ({ value: String(value), label: t(`${value} stars`, `${value} نجوم`) }))]}
        />
        <Field type="date" label={t("Written from", "كُتبت من")} value={from} max={to || undefined} onChange={(event) => setFrom(event.target.value)} />
        <Field type="date" label={t("Written until", "كُتبت حتى")} value={to} min={from || undefined} onChange={(event) => setTo(event.target.value)} />
      </div>
      <Loaded from={reviews}>
        {(all) => {
          const list = all.filter(fits);
          return list.length ? (
            <div className="max-w-3xl">
              <RatingLine average={averageOf(list)} count={list.length} />
              <ShowMore key={`${kind}${target}${feeling}${rating}${from}${to}${wanted}`} list={list}>
                {(shown) => <ReviewList reviews={shown} onChange={reviews.reload} titleOf={(review) => names.get(review.target_id)} />}
              </ShowMore>
            </div>
          ) : (
            <Empty title={t("No reviews match", "لا توجد تقييمات مطابقة")} />
          );
        }}
      </Loaded>
    </Page>
  );
}
