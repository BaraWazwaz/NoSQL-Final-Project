"use client";

import type { ReactNode } from "react";
import { useRouter } from "next/navigation";
import { remove } from "@/util/api";
import ConfirmButton from "./confirm";
import { useLanguage } from "./providers";

/** Stands at the end of the page, away from the everyday buttons. `label` names the kind: "Delete site". */
export default function DeletePlace({ api, place, backTo, label, children }: { api?: any; place?: any; backTo?: any; label?: any; children?: ReactNode }) {
  const { t, pick } = useLanguage();
  const router = useRouter();
  return (
    <div className="mt-14 max-w-3xl border-t border-line pt-6">
      <ConfirmButton
        label={label}
        title={t(`Delete ${pick(place.name)}?`, `حذف ${pick(place.name)}؟`)}
        confirmLabel={label}
        onConfirm={async () => {
          await remove(`${api}/${place.id}`);
          router.replace(backTo);
        }}
      >
        {children} {t("This cannot be undone.", "لا يمكن التراجع عن ذلك.")}
      </ConfirmButton>
    </div>
  );
}
