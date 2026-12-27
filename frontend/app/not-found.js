"use client";

import { useLanguage } from "@/components/providers";
import { Empty } from "@/components/states";
import { Button, Wrap } from "@/components/ui";

export default function NotFound() {
  const { t } = useLanguage();
  return (
    <Wrap className="py-10">
      <Empty title={t("This page does not exist", "هذه الصفحة غير موجودة")}>
        <Button href="/">{t("Go to the home page", "إلى الصفحة الرئيسية")}</Button>
      </Empty>
    </Wrap>
  );
}
