"use client";

import { useEffect, useState , type ReactNode } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { MENUS, ROLE_NAMES, activeItem, hasSidebar, homeOf, mayOpen } from "@/util/roles";
import DemoRoleSwitcher from "./demo-role-switcher";
import Icon from "./icon";
import { Avatar } from "./photo";
import { useLanguage, useSession } from "./providers";
import { Empty, Loaded, Splash } from "./states";
import { Button, Wrap } from "./ui";

const PUBLIC = ["/sign-in", "/sign-up"];

/** The frame around every page: decides who may see it and draws the menu of the account's role. */
export default function Shell({ children }: { children?: ReactNode }) {
  return (
    <>
      <Frame>{children}</Frame>
      <DemoRoleSwitcher />
    </>
  );
}

function Frame({ children }: { children?: ReactNode }) {
  const path = usePathname();
  const router = useRouter();
  const session = useSession();
  const { t } = useLanguage();
  const isPublic = PUBLIC.includes(path);
  const signedOut = !session.accountId;
  const goTo = signedOut && !isPublic ? "/sign-in" : !signedOut && isPublic ? "/" : null;

  useEffect(() => {
    if (goTo) router.replace(goTo);
  }, [goTo, router]);

  if (goTo) return <Splash />;
  if (signedOut) return <GuestFrame>{children}</GuestFrame>;
  if (session.error && !session.account) {
    return (
      <GuestFrame>
        <Wrap className="py-10">
          <Loaded page from={session} />
          <Button kind="outline" className="mt-4" onClick={session.signOut}>
            {t("Sign in with another account", "الدخول بحساب آخر")}
          </Button>
        </Wrap>
      </GuestFrame>
    );
  }
  if (!session.account) return <Splash />;

  const { role } = session.account;
  const page = mayOpen(role, path) ? (
    children
  ) : (
    <Wrap className="py-10">
      <Empty page title={t("This page is not for your account", "هذه الصفحة ليست لحسابك")}>
        <p>{t("Another account can open it.", "يمكن لحساب آخر فتحها.")}</p>
        <Button href={homeOf(role)}>{t("Go to your home page", "إلى صفحتك الرئيسية")}</Button>
      </Empty>
    </Wrap>
  );
  const Layout = hasSidebar(role) ? StaffFrame : VisitorFrame;
  return (
    <Layout menu={MENUS[role]} active={activeItem(MENUS[role], path)}>
      {page}
    </Layout>
  );
}

function SkipLink() {
  const { t } = useLanguage();
  return (
    <a href="#content" className="sr-only z-50 rounded bg-white p-3 text-ink focus:not-sr-only focus:absolute focus:m-2">
      {t("Skip to the page", "انتقل إلى محتوى الصفحة")}
    </a>
  );
}

function Brand({ className = "" }: { className?: string }) {
  const { t } = useLanguage();
  return (
    <Link href="/" className={`font-title text-lg font-semibold ${className}`}>
      {t("Palestinian Heritage", "تراث فلسطين")}
    </Link>
  );
}

function LanguageButton() {
  const { language, setLanguage } = useLanguage();
  const other = language === "ar" ? "en" : "ar";
  return (
    <button type="button" lang={other} onClick={() => setLanguage(other)} className="min-h-11 px-1 font-medium hover:underline">
      {other === "ar" ? "العربية" : "English"}
    </button>
  );
}

function ProfileLink({ showName = "hidden xl:inline" }: { showName?: any }) {
  const { pick, t } = useLanguage();
  const { account } = useSession();
  return (
    <Link href="/profile" className="flex min-h-11 min-w-11 items-center justify-end gap-2.5 hover:underline">
      <span className="sr-only">{t("My profile", "ملفي الشخصي")}</span>
      <Avatar person={account} className="size-9 text-sm" />
      <span className={showName}>{pick(account.name)}</span>
    </Link>
  );
}

function GuestFrame({ children }: { children?: ReactNode }) {
  return (
    <>
      <SkipLink />
      <header className="bg-brand text-white">
        <Wrap className="flex min-h-16 items-center justify-between">
          <Brand />
          <LanguageButton />
        </Wrap>
      </header>
      <div className="stitch" />
      <main id="content">{children}</main>
    </>
  );
}

/** Visitors and guides: a menu across the top, and at the bottom of the screen on phones. */
function VisitorFrame({ menu, active, children }: { menu?: any; active?: any; children?: ReactNode }) {
  const { t } = useLanguage();
  const current = (item) => (item.href === active?.href ? "page" : undefined);
  // Guides have no place at the bottom of a phone; people reach them from the tours.
  const currentOnPhone = active?.phone === false ? "/tours" : active?.href;
  return (
    <div className="flex min-h-dvh flex-col pb-16 lg:pb-0">
      <SkipLink />
      <header className="sticky top-0 z-20 bg-brand text-white">
        <Wrap className="flex min-h-16 items-center justify-between gap-6">
          <Brand />
          <nav aria-label={t("Main menu", "القائمة الرئيسية")} className="hidden gap-6 lg:flex">
            {menu.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                aria-current={current(item)}
                className="flex min-h-11 items-center underline-offset-8 hover:underline aria-[current=page]:font-semibold aria-[current=page]:underline"
              >
                {t(...item.label)}
              </Link>
            ))}
          </nav>
          <div className="flex items-center gap-4">
            <LanguageButton />
            <ProfileLink />
          </div>
        </Wrap>
      </header>
      <main id="content" className="flex-1">
        {children}
      </main>
      <nav
        aria-label={t("Main menu", "القائمة الرئيسية")}
        className="fixed inset-x-0 bottom-0 z-20 flex border-t border-line bg-white pb-[env(safe-area-inset-bottom)] lg:hidden"
      >
        {menu
          .filter((item) => item.phone !== false)
          .map((item) => (
            <Link
              key={item.href}
              href={item.href}
              aria-current={item.href === currentOnPhone ? "page" : undefined}
              className="flex min-h-16 min-w-0 flex-1 flex-col items-center justify-center gap-0.5 text-center text-xs text-soft aria-[current=page]:font-semibold aria-[current=page]:text-brand"
            >
              <Icon name={item.icon} />
              {t(...(item.short || item.label))}
            </Link>
          ))}
      </nav>
    </div>
  );
}

/** Desk, analyst and admin: a menu down the side, folded behind a button on phones. */
function StaffFrame({ menu, active, children }: { menu?: any; active?: any; children?: ReactNode }) {
  const { t } = useLanguage();
  const { account } = useSession();
  const [open, setOpen] = useState(false);
  return (
    <div className="min-h-dvh lg:flex">
      <SkipLink />
      <aside className="bg-brand text-white lg:sticky lg:top-0 lg:flex lg:h-dvh lg:w-60 lg:shrink-0 lg:flex-col lg:overflow-y-auto">
        <div className="flex min-h-16 items-center justify-between px-5 lg:min-h-20">
          <Brand />
          <button
            type="button"
            aria-expanded={open}
            aria-label={t("Menu", "القائمة")}
            onClick={() => setOpen(!open)}
            className="-me-2.5 grid size-11 place-items-center lg:hidden"
          >
            <Icon name={open ? "close" : "menu"} />
          </button>
        </div>
        <div className="stitch shrink-0" />
        <div className={`${open ? "flex" : "hidden"} flex-1 flex-col justify-between gap-6 p-3 lg:flex`}>
          <nav aria-label={t("Main menu", "القائمة الرئيسية")} className="flex flex-col gap-1">
            {menu.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setOpen(false)}
                aria-current={item.href === active?.href ? "page" : undefined}
                className="flex min-h-11 items-center gap-3 rounded-md px-3 hover:bg-brand-dark/60 aria-[current=page]:bg-brand-dark aria-[current=page]:font-semibold"
              >
                <Icon name={item.icon} className="size-5" />
                {t(...item.label)}
              </Link>
            ))}
          </nav>
          <div className="flex flex-col gap-1 border-t border-white/30 px-3 pt-3">
            <ProfileLink showName="" />
            <div className="flex items-center justify-between text-sm">
              {t(...ROLE_NAMES[account.role])}
              <LanguageButton />
            </div>
          </div>
        </div>
      </aside>
      <main id="content" className="min-w-0 flex-1">
        {children}
      </main>
    </div>
  );
}
