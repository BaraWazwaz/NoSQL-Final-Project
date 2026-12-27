"use client";

import { useParams, useRouter } from "next/navigation";
import fresh from "@/components/fresh";
import LoadPage from "@/components/load-page";
import { useLanguage } from "@/components/providers";
import TourForm from "@/components/tour-form";
import { Page } from "@/components/ui";
import { useApi } from "@/util/hooks";

function EditTourPage() {
  const { id } = useParams();
  const { t } = useLanguage();
  const router = useRouter();
  const tour = useApi(`/tours/${id}`);
  const back = `/guide/tours/${id}`;
  return (
    <LoadPage from={tour}>
      {(data) => (
        <Page title={t("Edit tour", "تعديل الجولة")}>
          <TourForm key={data.id} tour={data} backTo={back} onSaved={() => router.replace(back)} />
        </Page>
      )}
    </LoadPage>
  );
}

export default fresh(EditTourPage);
