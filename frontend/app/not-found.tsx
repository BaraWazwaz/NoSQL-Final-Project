"use client";

import { useLanguage } from "@/components/providers";
import { Empty } from "@/components/states";
import { Button, Wrap } from "@/components/ui";

export default function NotFound() {
  const { t } = useLanguage();
  return (
    <Wrap className="py-10">
      <Empty page title={t("This page does not exist", "هذه الصفحة غير موجودة")}>
        <p>{t("Check the address, or start from the home page.", "تأكد من العنوان، أو ابدأ من الصفحة الرئيسية.")}</p>
        <Button href="/">{t("Go to the home page", "إلى الصفحة الرئيسية")}</Button>
      </Empty>
    </Wrap>
  );
}
