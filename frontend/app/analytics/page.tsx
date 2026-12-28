"use client";

import { useState } from "react";
import { BarChart, RankChart } from "@/components/charts";
import { Field } from "@/components/fields";
import { useLanguage } from "@/components/providers";
import { ReviewCount } from "@/components/reviews";
import { Loaded } from "@/components/states";
import { Choices, Page, Section, Stars } from "@/components/ui";
import { query } from "@/util/api";
import { countArabic, dayEdge, formatDay, formatMonth, formatNumber, monthName, weekdayName, withDate } from "@/util/format";
import { useApi } from "@/util/hooks";

const SEASONS = { winter: ["Winter", "الشتاء"], spring: ["Spring", "الربيع"], summer: ["Summer", "الصيف"], autumn: ["Autumn", "الخريف"] };

export default function DashboardPage() {
  const { t } = useLanguage();
  const [type, setType] = useState("TOUR");
  const [kind, setKind] = useState("BOOKING");
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const range = {
    start: dayEdge(from),
    end: dayEdge(to, true),
  };
  const kinds = [
    { value: "VIEW", label: t("Views", "المشاهدات") },
    { value: "BOOKING", label: t("Bookings", "الحجوزات") },
    { value: "ATTENDANCE", label: t("Attendance", "الحضور") },
    { value: "REVIEW_POSITIVE", label: t("Positive reviews", "التقييمات الإيجابية") },
    { value: "REVIEW_NEGATIVE", label: t("Negative reviews", "التقييمات السلبية") },
  ];
  const kindName = kinds.find(({ value }) => value === kind)!.label;

  return (
    <Page
      title={t("Dashboard", "لوحة التحليلات")}
      note={from || to ? t("The chosen dates", "التواريخ المختارة") : t("Everything recorded so far", "كل ما سُجّل حتى الآن")}
    >
      <div className="flex flex-col gap-12">
        <div className="flex flex-wrap items-end gap-x-6 gap-y-4">
          <Choices
            label={t("What to measure", "ما الذي نقيسه")}
            value={type}
            onChange={setType}
            options={[
              { value: "TOUR", label: t("Tours", "الجولات") },
              { value: "SITE", label: t("Sites", "المواقع") },
              { value: "GUESTHOUSE", label: t("Guesthouses", "بيوت الضيافة") },
            ]}
          />
          <div className="grid w-full grid-cols-2 gap-4 sm:w-auto">
            <Field type="date" label={t("From", "من")} value={from} max={to || undefined} onChange={(event) => setFrom(event.target.value)} />
            <Field type="date" label={t("To", "إلى")} value={to} min={from || undefined} onChange={(event) => setTo(event.target.value)} />
          </div>
        </div>
        <Totals type={type} range={range} />
        <Field className="-mb-4 max-w-sm" label={t("Show in the charts", "اعرض في الرسوم")} value={kind} onChange={(event) => setKind(event.target.value)} options={kinds} />
        <div className="grid gap-12 xl:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
          <Activity type={type} kind={kind} kindName={kindName} range={range} />
          <TopListings type={type} kind={kind} kindName={kindName} range={range} />
        </div>
        <OneListing key={type} type={type} kind={kind} kindName={kindName} range={range} />
        <TopRated type={type} />
      </div>
    </Page>
  );
}

function Totals({ type, range }: { type?: any; range?: any }) {
  const { t, language } = useLanguage();
  const totals = useApi(`/analytics/listing-types/${type}/totals${query(range)}`);
  const lead = useApi(`/analytics/lead-times${query({ listing_type: type })}`);
  const show = (value) => formatNumber(value, language);
  const days = lead.data?.count ? Math.round(lead.data.mean_hours / 24) : null;
  return (
    <div className="min-h-88 sm:min-h-58 lg:min-h-36">
      <Loaded from={totals}>
        {(sum) => (
          <dl className="grid grid-cols-2 gap-x-8 gap-y-6 border-t-[1.5px] border-b border-t-ink border-b-line py-6 sm:grid-cols-3 lg:grid-cols-5">
            {[
              [show(sum.VIEW), t("views", "المشاهدات")],
              [show(sum.BOOKING), t("bookings", "الحجوزات")],
              [show(sum.ATTENDANCE), t("attended", "الحضور")],
              [
                `${show(sum.REVIEW_POSITIVE)} / ${show(sum.REVIEW_NEGATIVE)}`,
                t("positive / negative reviews", "التقييمات الإيجابية / السلبية"),
              ],
              days !== null && [t(days === 1 ? "1 day" : `${days} days`, countArabic(days, ["يوم واحد", "يومان", "أيام", "يومًا", "يوم"])), t("booked ahead on average, all dates", "متوسط مدة الحجز المسبق، لكل التواريخ")],
            ]
              .filter((item): item is string[] => Boolean(item))
              .map(([value, name]) => (
                <div key={name} className="flex flex-col-reverse justify-end">
                  <dt className="text-soft">{name}</dt>
                  <dd className="font-title text-3xl font-bold">{value}</dd>
                </div>
              ))}
          </dl>
        )}
      </Loaded>
    </div>
  );
}

function Activity({ type, kind, kindName, range }: { type?: any; kind?: any; kindName?: any; range?: any }) {
  const { t, language } = useLanguage();
  const [by, setBy] = useState("month");
  const counts = useApi(`/analytics/activity-by-${by}${query({ kind, listing_type: type, ...range })}`);
  const nameOf = (key) => (by === "month" ? monthName(key, language) : by === "weekday" ? weekdayName(Number(key), language) : t(...SEASONS[key]));
  const title = t(`${kindName} by ${by === "weekday" ? "day of the week" : by}`, `${kindName} حسب ${{ month: "الشهر", weekday: "يوم الأسبوع", season: "الفصل" }[by]}`);
  return (
    <Section title={title} className="min-w-0">
      <Choices
        label={t("Group by", "التجميع حسب")}
        value={by}
        onChange={setBy}
        options={[
          { value: "month", label: t("Month", "الشهر") },
          { value: "weekday", label: t("Day of the week", "يوم الأسبوع") },
          { value: "season", label: t("Season", "الفصل") },
        ]}
      />
      <p className="mt-3 text-sm text-soft">{t("All years added together", "مجموع كل السنوات")}</p>
      <div className="mt-5">
        <Loaded from={counts}>{(data) => <BarChart label={title} bars={Object.entries(data).map(([key, value]) => ({ name: nameOf(key), value }))} />}</Loaded>
      </div>
    </Section>
  );
}

/** Tours repeat under one title, so their rows also need the date. */
function useTitleOf(type) {
  const { pick, language } = useLanguage();
  const tours = useApi(type === "TOUR" ? "/tours" : null);
  return ({ id, title }) => {
    const tour = tours.data?.find((other) => other.id === id);
    return tour ? withDate(pick(title), tour.starts_at, language) : pick(title);
  };
}

function TopListings({ type, kind, kindName, range }: { type?: any; kind?: any; kindName?: any; range?: any }) {
  const { t } = useLanguage();
  const titleOf = useTitleOf(type);
  const rows = useApi(`/analytics/top-listings${query({ listing_type: type, kind, limit: "8", ...range })}`);
  return (
    <Section title={t(`Top by ${kindName.toLowerCase()}`, `الأعلى في ${kindName}`)} className="min-w-0">
      <Loaded from={rows}>
        {(list) => <RankChart rows={list.map(({ listing, count }) => ({ id: listing.id, name: titleOf(listing), value: count }))} />}
      </Loaded>
    </Section>
  );
}

/** The API leaves out the days or months in which nothing happened; a chart needs them as zeros. */
function withGaps(points, bucket) {
  const known = new Map(points.map(({ t: at, value }) => [Date.parse(at), value]));
  const all: { t: string; value: any }[] = [];
  if (!points.length) return all;
  const last = Date.parse(points.at(-1).t);
  for (const day = new Date(points[0].t); day.getTime() <= last; ) {
    all.push({ t: day.toISOString(), value: known.get(day.getTime()) || 0 });
    if (bucket === "month") day.setUTCMonth(day.getUTCMonth() + 1);
    else day.setUTCDate(day.getUTCDate() + 1);
  }
  return all;
}

function OneListing({ type, kind, kindName, range }: { type?: any; kind?: any; kindName?: any; range?: any }) {
  const { t, pick, language } = useLanguage();
  const options = useApi({ TOUR: "/tours", SITE: "/sites", GUESTHOUSE: "/guesthouses" }[type]);
  const [chosen, setChosen] = useState("");
  const [words, setWords] = useState("");
  const [bucket, setBucket] = useState("month");
  const id = chosen || options.data?.[0]?.id;
  const series = useApi(id ? `/analytics/timeseries${query({ listing_type: type, listing_id: id, kind, bucket, ...range })}` : null);
  const totals = useApi(id ? `/analytics/listings/${type}/${id}/totals${query(range)}` : null);
  const number = (value) => formatNumber(value || 0, language);
  const title = t("One tour or place over time", "جولة أو مكان واحد بمرور الوقت");
  if (!options.data) {
    return (
      <Section title={title}>
        <Loaded from={options} />
      </Section>
    );
  }
  return (
    <Section title={title}>
      <div className="mb-5 grid gap-4 sm:grid-cols-[minmax(0,1fr)_minmax(0,2fr)_minmax(0,1fr)]">
        <Field type="search" label={t("Find by name", "بحث بالاسم")} maxLength={80} value={words} onChange={(event) => setWords(event.target.value)} />
        <Field
          label={{ TOUR: t("Tour", "الجولة"), SITE: t("Site", "الموقع"), GUESTHOUSE: t("Guesthouse", "بيت الضيافة") }[type]}
          value={id || ""}
          onChange={(event) => setChosen(event.target.value)}
          options={(options.data || [])
            .map((item) => ({ value: item.id, label: item.title ? withDate(pick(item.title), item.starts_at, language) : pick(item.name) }))
            .filter((option) => option.value === id || option.label.toLowerCase().includes(words.trim().toLowerCase()))}
        />
        <Field
          label={t("Group by", "التجميع حسب")}
          value={bucket}
          onChange={(event) => setBucket(event.target.value)}
          options={[
            { value: "month", label: t("Month", "الشهر") },
            { value: "day", label: t("Day", "اليوم") },
          ]}
        />
      </div>
      {totals.data && (
        <p className="mb-5 text-soft">
          {t(
            `${number(totals.data.VIEW)} views, ${number(totals.data.BOOKING)} bookings, ${number(totals.data.ATTENDANCE)} attended, ${number(totals.data.REVIEW_POSITIVE)} positive and ${number(totals.data.REVIEW_NEGATIVE)} negative reviews`,
            `المشاهدات: ${number(totals.data.VIEW)}، الحجوزات: ${number(totals.data.BOOKING)}، الحضور: ${number(totals.data.ATTENDANCE)}، التقييمات الإيجابية: ${number(totals.data.REVIEW_POSITIVE)}، السلبية: ${number(totals.data.REVIEW_NEGATIVE)}`,
          )}
        </p>
      )}
      <h3 className="mb-3 font-semibold">{kindName}</h3>
      {id && (
        <Loaded from={series}>
          {(points) => (
            <BarChart
              label={`${title}: ${kindName}`}
              bars={withGaps(points, bucket).map(({ t: at, value }) => ({
                name: bucket === "month" ? formatMonth(at, language) : formatDay(at, language),
                key: at,
                value,
              }))}
            />
          )}
        </Loaded>
      )}
    </Section>
  );
}

function TopRated({ type }: { type?: any }) {
  const { t, language } = useLanguage();
  const [target, setTarget] = useState(type);
  const titleOf = useTitleOf(target);
  const rows = useApi(`/analytics/top-rated${query({ target_type: target })}`);
  return (
    <Section title={t("Best rated, all dates", "الأعلى تقييمًا، لكل التواريخ")}>
      <Choices
        label={t("Best rated", "الأعلى تقييمًا")}
        value={target}
        onChange={setTarget}
        options={[
          { value: "TOUR", label: t("Tours", "الجولات") },
          { value: "SITE", label: t("Sites", "المواقع") },
          { value: "GUESTHOUSE", label: t("Guesthouses", "بيوت الضيافة") },
          { value: "GUIDE", label: t("Guides", "المرشدون") },
        ]}
      />
      <div className="mt-5">
        <Loaded from={rows}>
          {(list) =>
            list.length ? (
              <ol className="divide-y divide-line border-y border-line">
                {list.slice(0, 8).map((row) => (
                  <li key={row.target.id} className="flex flex-wrap items-center justify-between gap-x-6 gap-y-1 py-3">
                    <span className="font-semibold">{titleOf(row.target)}</span>
                    <span className="flex items-center gap-2">
                      <Stars rating={row.average_rating} className="size-4" />
                      <strong>{formatNumber(row.average_rating, language)}</strong>
                      <span className="text-soft">
                        <ReviewCount count={row.review_count} />
                      </span>
                    </span>
                  </li>
                ))}
              </ol>
            ) : (
              <p className="text-soft">{t("No reviews yet.", "لا توجد تقييمات بعد.")}</p>
            )
          }
        </Loaded>
      </div>
    </Section>
  );
}
