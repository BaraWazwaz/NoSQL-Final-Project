"use client";

// TEMPORARY, for the demo only: Ctrl + . (Cmd + . on a Mac) opens a small menu to become another role.
// To remove it: delete this file and its two lines in shell.js.

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { MENUS, ROLE_NAMES, homeOf } from "@/util/roles";
import { useLanguage, useSession } from "./providers";

const ACCOUNTS = {
  VISITOR: "acc-visitor-sara",
  GUIDE: "acc-guide-yousef",
  DESK: "acc-desk",
  ANALYST: "acc-analyst",
  ADMIN: "acc-admin",
};

export default function DemoRoleSwitcher() {
  const [open, setOpen] = useState(false);
  const { t } = useLanguage();
  const { account, signIn } = useSession();
  const router = useRouter();

  useEffect(() => {
    const onKey = (event) => {
      // `code` is the key's place on the keyboard, so it also works while typing Arabic.
      if ((event.ctrlKey || event.metaKey) && event.code === "Period") {
        event.preventDefault();
        setOpen((shown) => !shown);
      } else if (event.key === "Escape") {
        setOpen(false);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  if (!open) return null;

  const become = (role) => {
    setOpen(false);
    signIn(ACCOUNTS[role]);
    router.push(homeOf(role));
  };

  return (
    <div
      role="dialog"
      aria-label={t("Demo: switch role", "للعرض: تبديل الدور")}
      className="fixed end-4 bottom-20 z-50 w-56 rounded-md border-[1.5px] border-ink bg-white p-2 shadow-lg lg:bottom-4"
    >
      <p className="px-3 py-1.5 text-sm text-soft">{t("Demo: switch role", "للعرض: تبديل الدور")}</p>
      {Object.keys(MENUS).map((role, i) => (
        <button
          key={role}
          type="button"
          autoFocus={i === 0}
          aria-pressed={account?.role === role}
          onClick={() => become(role)}
          className="block min-h-11 w-full rounded px-3 text-start hover:bg-line/60 aria-pressed:bg-brand aria-pressed:font-semibold aria-pressed:text-white"
        >
          {t(...ROLE_NAMES[role])}
        </button>
      ))}
    </div>
  );
}
