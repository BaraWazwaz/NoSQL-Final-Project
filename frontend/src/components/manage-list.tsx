"use client";

import { useState } from "react";
import { query } from "@/util/api";
import { useApi, useDebounced } from "@/util/hooks";
import { Field } from "./fields";
import Photo from "./photo";
import { useLanguage } from "./providers";
import { Empty, Loaded } from "./states";
import { Button, City, Page } from "./ui";

/** The admin's list of sites or guesthouses, each with an Edit button. */
export default function ManageList({ title, newLabel, api, base }: { title?: any; newLabel?: any; api?: any; base?: any }) {
  const { t, pick } = useLanguage();
  const [city, setCity] = useState("");
  const places = useApi(`${api}${query({ city: useDebounced(city.trim()) })}`);
  return (
    <Page title={title} actions={<Button href={`${base}/new`}>{newLabel}</Button>}>
      <Field className="mb-6 max-w-sm" type="search" label={t("City", "المدينة")} placeholder={t("Like: Bethlehem", "مثل: بيت لحم")} maxLength={80} value={city} onChange={(event) => setCity(event.target.value)} />
      <Loaded from={places}>
        {(list) =>
          list.length ? (
            <ul className="divide-y divide-line border-y border-line">
              {list.map((place) => (
                <li key={place.id} className="flex items-center gap-4 py-3">
                  <Photo photo={place.photo} id={place.id} className="h-14 w-21 shrink-0 rounded-md" />
                  <span className="min-w-0 flex-1">
                    <span className="block font-semibold">{pick(place.name)}</span>
                    <span className="text-soft">
                      <City city={place.city} />
                    </span>
                  </span>
                  <Button kind="outline" href={`${base}/${place.id}`} aria-label={t(`Edit ${pick(place.name)}`, `تعديل ${pick(place.name)}`)}>
                    {t("Edit", "تعديل")}
                  </Button>
                </li>
              ))}
            </ul>
          ) : (
            <Empty title={t("Nothing found", "لا توجد نتائج")} />
          )
        }
      </Loaded>
    </Page>
  );
}
