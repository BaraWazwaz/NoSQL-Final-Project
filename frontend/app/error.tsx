"use client";

import { useLanguage } from "@/components/providers";
import { BackButton, Empty } from "@/components/states";
import { Button, Wrap } from "@/components/ui";

/** Shown in place of a page that broke; the menu around it keeps working. */
export default function ErrorPage({ reset }: { reset?: any }) {
  const { t } = useLanguage();
  return (
    <Wrap className="py-10">
      <Empty page role="alert" title={t("Something went wrong on this page", "حدث خطأ في هذه الصفحة")}>
        <p>{t("Please try again. If it happens again, go back and open the page once more.", "حاول مرة أخرى. وإن تكرر الخطأ فارجع وافتح الصفحة من جديد.")}</p>
        <div className="flex flex-wrap justify-center gap-3">
          <Button onClick={reset}>{t("Try again", "حاول مرة أخرى")}</Button>
          <BackButton />
        </div>
      </Empty>
    </Wrap>
  );
}
