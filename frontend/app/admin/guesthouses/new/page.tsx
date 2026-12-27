"use client";

import { useRouter } from "next/navigation";
import fresh from "@/components/fresh";
import PlaceForm from "@/components/place-form";
import { useLanguage } from "@/components/providers";
import { Page } from "@/components/ui";

function NewGuesthousePage() {
  const { t } = useLanguage();
  const router = useRouter();
  return (
    <Page title={t("New guesthouse", "بيت ضيافة جديد")} note={t("Rooms and contacts come after this step.", "تُضاف الغرف ووسائل التواصل بعد هذه الخطوة.")}>
      <PlaceForm api="/guesthouses" backTo="/admin/guesthouses" onSaved={(house) => router.replace(`/admin/guesthouses/${house.id}`)} />
    </Page>
  );
}

export default fresh(NewGuesthousePage);
