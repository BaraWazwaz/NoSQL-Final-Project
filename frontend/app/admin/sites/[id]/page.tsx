"use client";

import { useParams } from "next/navigation";
import DeletePlace from "@/components/delete-place";
import fresh from "@/components/fresh";
import LoadPage from "@/components/load-page";
import PlaceForm from "@/components/place-form";
import { useLanguage } from "@/components/providers";
import { Page, TextLink } from "@/components/ui";
import { useApi } from "@/util/hooks";

function EditSitePage() {
  const { id } = useParams();
  const { t, pick } = useLanguage();
  const site = useApi(`/sites/${id}`);
  const list = "/admin/sites";
  return (
    <LoadPage from={site}>
      {(data) => (
        <Page title={pick(data.name)} note={<TextLink href={`/sites/${data.id}`}>{t("See the public page", "عرض صفحة الموقع")}</TextLink>}>
          <PlaceForm api="/sites" place={data} backTo={list} onSaved={site.reload} showSaved />
          <DeletePlace api="/sites" place={data} backTo={list} label={t("Delete site", "حذف الموقع")}>
            {t("A site that a tour visits cannot be deleted.", "لا يمكن حذف موقع تزوره جولة.")}
          </DeletePlace>
        </Page>
      )}
    </LoadPage>
  );
}

export default fresh(EditSitePage);
