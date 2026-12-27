"use client";

import { useLanguage } from "@/components/providers";
import TourList from "@/components/tour-list";

export default function DeskToursPage() {
  const { t } = useLanguage();
  return <TourList startWith="" title={t("Tours", "الجولات")} hrefOf={(tour) => `/desk/tours/${tour.id}`} />;
}
