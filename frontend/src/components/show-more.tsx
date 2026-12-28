"use client";

import { useState, type ReactNode } from "react";
import { useLanguage } from "./providers";
import { Button } from "./ui";

/** Draws the first `step` items of a long list, and a button for the next ones. Give it a `key` that changes with the filters to start over. */
export default function ShowMore({ list, step = 20, children }: { list: any[]; step?: number; children: (shown: any[]) => ReactNode }) {
  const { t } = useLanguage();
  const [count, setCount] = useState(step);
  return (
    <>
      {children(list.slice(0, count))}
      {count < list.length && (
        <div className="mt-6">
          <Button kind="outline" onClick={() => setCount(count + step)}>
            {t(`Show more (${list.length - count} left)`, `عرض المزيد (المتبقي ${list.length - count})`)}
          </Button>
        </div>
      )}
    </>
  );
}
