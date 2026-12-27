"use client";

import { useParams, useRouter } from "next/navigation";
import DeletePlace from "@/components/delete-place";
import fresh from "@/components/fresh";
import LoadPage from "@/components/load-page";
import PlaceForm from "@/components/place-form";
import { useLanguage } from "@/components/providers";
import { Page } from "@/components/ui";
import { useApi } from "@/util/hooks";

function EditSitePage() {
  const { id } = useParams();
  const { t, pick } = useLanguage();
  const router = useRouter();
  const site = useApi(`/sites/${id}`);
  const list = "/admin/sites";
  return (
    <LoadPage from={site}>
      {(data) => (
        <Page
          title={pick(data.name)}
          actions={
            <DeletePlace api="/sites" place={data} backTo={list}>
              {t("A site that a tour visits cannot be deleted.", "لا يمكن حذف موقع تزوره جولة.")}
            </DeletePlace>
          }
        >
          <PlaceForm api="/sites" place={data} backTo={list} onSaved={() => router.push(list)} />
        </Page>
      )}
    </LoadPage>
  );
}

export default fresh(EditSitePage);
