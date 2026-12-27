"use client";

import { useRouter } from "next/navigation";
import { remove } from "@/util/api";
import ConfirmButton from "./confirm";
import { useLanguage } from "./providers";

export default function DeletePlace({ api, place, backTo, children }) {
  const { t, pick } = useLanguage();
  const router = useRouter();
  return (
    <ConfirmButton
      label={t("Delete", "حذف")}
      title={t(`Delete ${pick(place.name)}?`, `حذف ${pick(place.name)}؟`)}
      confirmLabel={t("Delete", "حذف")}
      onConfirm={async () => {
        await remove(`${api}/${place.id}`);
        router.replace(backTo);
      }}
    >
      {children} {t("This cannot be undone.", "لا يمكن التراجع عن ذلك.")}
    </ConfirmButton>
  );
}
