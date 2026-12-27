"use client";

import TourList from "@/components/tour-list";
import { useLanguage } from "@/components/providers";
import { TextLink } from "@/components/ui";

export default function ToursPage() {
  const { t } = useLanguage();
  return <TourList title={t("Tours", "الجولات")} actions={<TextLink href="/guides">{t("Meet the guides", "تعرّف على المرشدين")}</TextLink>} />;
}
