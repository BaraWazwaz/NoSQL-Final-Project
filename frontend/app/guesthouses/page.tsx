"use client";

import fresh from "@/components/fresh";
import PlaceList from "@/components/place-list";
import { useLanguage } from "@/components/providers";

function GuesthousesPage() {
  const { t } = useLanguage();
  return (
    <PlaceList title={t("Guesthouses", "بيوت الضيافة")} base="/guesthouses" searchHint={t("Like: garden and breakfast", "مثل: حديقة وإفطار")} />
  );
}

export default fresh(GuesthousesPage);
