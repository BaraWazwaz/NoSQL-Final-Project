"use client";

import type { ReactNode } from "react";
import { useLanguage } from "./providers";
import { Loaded, OutOfDate } from "./states";
import { Wrap, useTitle } from "./ui";

/** Like Loaded, for pages that draw their own frame once the data is here. */
export default function LoadPage({ from, children }: { from?: any; children: (data: any) => ReactNode }) {
  if (!from.data) return <Waiting from={from} />;
  return (
    <>
      {from.error && (
        <Wrap className="pt-6">
          <OutOfDate from={from} />
        </Wrap>
      )}
      {children(from.data)}
    </>
  );
}

function Waiting({ from }: { from?: any }) {
  const { t } = useLanguage();
  useTitle(from.error ? null : t("Loading…", "جارٍ التحميل…")); // instead of the title of the page before
  return (
    <Wrap className="py-10">
      <Loaded page from={from} />
    </Wrap>
  );
}
