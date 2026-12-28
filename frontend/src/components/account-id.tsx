"use client";

import { useState } from "react";
import { useLanguage } from "./providers";
import { Button } from "./ui";

/** A new account's ID with a button that copies it: it is the only way to sign in. */
export default function AccountId({ id }: { id?: any }) {
  const { t } = useLanguage();
  const [copied, setCopied] = useState(false);
  const copy = () =>
    navigator.clipboard.writeText(id).then(
      () => setCopied(true),
      () => {}, // the browser refused; the ID can still be selected
    );
  return (
    <div className="flex w-full flex-wrap items-center justify-between gap-3 rounded-md bg-olive-tint p-4">
      <p dir="ltr" className="min-w-0 text-xl font-semibold wrap-anywhere select-all">
        {id}
      </p>
      <Button kind="outline" onClick={copy}>
        {copied ? t("Copied", "تم النسخ") : t("Copy", "نسخ")}
      </Button>
      <span role="status" className="sr-only">
        {copied && t("Copied", "تم النسخ")}
      </span>
    </div>
  );
}
