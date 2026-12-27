"use client";

import { useRouter } from "next/navigation";
import fresh from "@/components/fresh";
import { useLanguage } from "@/components/providers";
import TourForm from "@/components/tour-form";
import { Page } from "@/components/ui";

function NewTourPage() {
  const { t } = useLanguage();
  const router = useRouter();
  return (
    <Page title={t("New tour", "جولة جديدة")}>
      <TourForm backTo="/guide/tours" onSaved={(tour) => router.replace(`/guide/tours/${tour.id}`)} />
    </Page>
  );
}

export default fresh(NewTourPage);
