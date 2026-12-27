"use client";

import { useState } from "react";
import { GuideLink } from "@/components/cards";
import { Field } from "@/components/fields";
import { useLanguage } from "@/components/providers";
import { Empty, Loaded } from "@/components/states";
import { Page } from "@/components/ui";
import { query } from "@/util/api";
import { useApi } from "@/util/hooks";

export default function GuidesPage() {
  const { t, pick } = useLanguage();
  const [site, setSite] = useState("");
  const sites = useApi("/sites");
  const guides = useApi(`/guides${query({ site_id: site })}`);
  return (
    <Page title={t("Guides", "المرشدون")}>
      <Field
        className="mb-8 max-w-sm"
        label={t("Site the guide knows", "موقع يعرفه المرشد")}
        value={site}
        onChange={(event) => setSite(event.target.value)}
        options={[
          { value: "", label: t("All sites", "كل المواقع") },
          ...(sites.data || []).map((place) => ({ value: place.id, label: pick(place.name) })),
        ]}
      />
      <Loaded from={guides}>
        {(list) =>
          list.length ? (
            <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {list.map((guide) => (
                <li key={guide.id} className="rounded-md border border-line px-4 py-2">
                  <GuideLink guide={guide} />
                </li>
              ))}
            </ul>
          ) : (
            <Empty title={t("No guide knows this site yet", "لا يوجد مرشد يعرف هذا الموقع بعد")} />
          )
        }
      </Loaded>
    </Page>
  );
}
