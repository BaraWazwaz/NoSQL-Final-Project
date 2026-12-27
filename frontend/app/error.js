"use client";

import { useLanguage } from "@/components/providers";
import { Empty } from "@/components/states";
import { Button, Wrap } from "@/components/ui";

/** Shown in place of a page that broke; the menu around it keeps working. */
export default function ErrorPage({ reset }) {
  const { t } = useLanguage();
  return (
    <Wrap className="py-10">
      <Empty title={t("Something went wrong on this page", "حدث خطأ في هذه الصفحة")}>
        <Button onClick={reset}>{t("Try again", "حاول مرة أخرى")}</Button>
      </Empty>
    </Wrap>
  );
}
