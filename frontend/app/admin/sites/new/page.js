"use client";

import { useRouter } from "next/navigation";
import fresh from "@/components/fresh";
import PlaceForm from "@/components/place-form";
import { useLanguage } from "@/components/providers";
import { Page } from "@/components/ui";

function NewSitePage() {
  const { t } = useLanguage();
  const router = useRouter();
  return (
    <Page title={t("New site", "موقع جديد")}>
      <PlaceForm api="/sites" backTo="/admin/sites" onSaved={(site) => router.replace(`/admin/sites/${site.id}`)} />
    </Page>
  );
}

export default fresh(NewSitePage);
