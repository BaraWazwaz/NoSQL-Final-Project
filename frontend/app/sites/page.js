"use client";

import fresh from "@/components/fresh";
import PlaceList from "@/components/place-list";
import { useLanguage } from "@/components/providers";

function SitesPage() {
  const { t } = useLanguage();
  return <PlaceList title={t("Heritage sites", "المواقع التراثية")} base="/sites" searchHint={t("Like: ancient churches", "مثل: كنائس قديمة")} />;
}

export default fresh(SitesPage);
