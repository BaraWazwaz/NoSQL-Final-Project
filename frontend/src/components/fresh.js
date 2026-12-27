"use client";

import { useRouter } from "next/navigation";

/** Next.js keeps pages it leaves in memory with everything typed into them. This starts `Page` clean on every new visit. */
export default function fresh(Page) {
  return function FreshPage() {
    return <Page key={useRouter().bfcacheId} />;
  };
}
