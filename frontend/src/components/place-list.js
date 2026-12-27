"use client";

import { useState } from "react";
import { useSearchParams } from "next/navigation";
import { query } from "@/util/api";
import { useApi, useDebounced } from "@/util/hooks";
import { Grid, PlaceCard } from "./cards";
import { Field } from "./fields";
import { useLanguage } from "./providers";
import { Empty, Loaded } from "./states";
import { Page } from "./ui";

/** Sites or guesthouses with a meaning-based search or a city filter: the API takes one at a time. */
export default function PlaceList({ title, base, searchHint }) {
  const { t } = useLanguage();
  const asked = useSearchParams().get("q") || "";
  const [seen, setSeen] = useState(asked);
  const [words, setWords] = useState(asked);
  const [city, setCity] = useState("");
  if (asked !== seen) {
    // The home page's search box led here again with other words.
    setSeen(asked);
    setWords(asked);
    setCity("");
  }
  const settledWords = useDebounced(words.trim());
  const settledCity = useDebounced(city.trim());
  const places = useApi(settledWords ? `${base}/search${query({ q: settledWords })}` : `${base}${query({ city: settledCity })}`);

  return (
    <Page title={title}>
      <div role="search" className="mb-8 grid gap-4 sm:grid-cols-2 lg:max-w-3xl">
        <Field
          type="search"
          label={t("Search", "بحث")}
          placeholder={searchHint}
          maxLength={200}
          value={words}
          onChange={(event) => {
            setWords(event.target.value);
            setCity("");
          }}
        />
        <Field
          type="search"
          label={t("City", "المدينة")}
          placeholder={t("Bethlehem", "بيت لحم")}
          maxLength={80}
          value={city}
          onChange={(event) => {
            setCity(event.target.value);
            setWords("");
          }}
        />
      </div>
      <Loaded from={places}>
        {(list) =>
          list.length ? (
            <Grid>
              {list.map((place) => (
                <PlaceCard key={place.id} place={place} base={base} />
              ))}
            </Grid>
          ) : (
            <Empty title={t("Nothing found", "لا توجد نتائج")}>
              <p>{t("Try other words or another city.", "جرّب كلمات أخرى أو مدينة أخرى.")}</p>
            </Empty>
          )
        }
      </Loaded>
    </Page>
  );
}
