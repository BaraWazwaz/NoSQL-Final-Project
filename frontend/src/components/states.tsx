"use client";

import type { ReactNode } from "react";
import { useRouter } from "next/navigation";
import { Button, useTitle } from "./ui";
import { useLanguage, useSession } from "./providers";

/** Shown before the browser knows the language, so it has no words. */
export function Splash() {
  return (
    <div className="flex min-h-dvh flex-col bg-white" aria-busy="true">
      <title>Palestinian Heritage</title>
      <div className="h-16 bg-brand" />
      <div className="stitch" />
    </div>
  );
}

const OUR_SIDE = ["Something went wrong on our side. Please try again in a moment.", "حدث خطأ من جهتنا. حاول مرة أخرى بعد قليل."];
// What people read for each error code of the API, in [English, Arabic].
const ERRORS: Record<string, string[]> = {
  NETWORK: ["We can't connect right now. Check your internet connection and try again.", "تعذّر الاتصال. تأكد من اتصالك بالإنترنت ثم حاول مرة أخرى."],
  SERVICE_UNAVAILABLE: OUR_SIDE,
  ERROR: OUR_SIDE,
  UNAUTHORIZED: ["We don't know this account ID. Check it, or create a new account.", "لا نعرف معرّف الحساب هذا. تأكد منه أو أنشئ حسابًا جديدًا."],
  FORBIDDEN: ["Your account can't do this.", "لا يملك هذا الحساب صلاحية هذا الإجراء."],
  NOT_FOUND: ["This no longer exists. Refresh the page.", "لم يعد هذا موجودًا. حدّث الصفحة."],
  CAPACITY_EXCEEDED: ["There are no places left.", "لا توجد أماكن متاحة."],
  DUPLICATE_BOOKING: ["You already have a seat on this tour.", "لديك مقعد في هذه الجولة بالفعل."],
  BOOKING_EXPIRED: ["The time to pay is over. You can book again.", "انتهت مهلة الدفع. يمكنك الحجز من جديد."],
  INVALID_TRANSITION: ["This booking has changed. Refresh the page.", "تغيّرت حالة هذا الحجز. حدّث الصفحة."],
};
// CONFLICT and INVALID cover many cases, so these go by the server's words.
const MESSAGES: [RegExp, ...string[]][] = [
  [/email already exists/, "An account with this email already exists.", "يوجد حساب بهذا البريد الإلكتروني."],
  [/used by a tour/, "This site can't be deleted because a tour visits it.", "لا يمكن حذف هذا الموقع لأن جولة تزوره."],
  [/Guesthouse has bookings/, "This guesthouse can't be deleted because it has bookings.", "لا يمكن حذف بيت الضيافة لأن عليه حجوزات."],
  [/room has active bookings/, "This room can't be deleted because it has active bookings.", "لا يمكن حذف الغرفة لأن عليها حجوزات قائمة."],
  [/cannot be booked/, "This tour can't be booked any more.", "لم يعد الحجز متاحًا في هذه الجولة."],
  [/already started/, "It has already started, so it can't be cancelled.", "لا يمكن الإلغاء بعد البداية."],
  [/already reviewed/, "You have already reviewed this. You can edit your review.", "كتبت تقييمًا لهذا من قبل. يمكنك تعديله."],
  [/start in the future|must be in the future/, "Choose a time in the future.", "اختر موعدًا في المستقبل."],
  [/ends_at must be after/, "The end must be after the start.", "يجب أن تكون النهاية بعد البداية."],
  [/available_to is before/, "The last night must be after the first.", "يجب أن تكون آخر ليلة بعد أول ليلة."],
  [/larger than 5 MB/, "The photo is larger than 5 MB.", "حجم الصورة أكبر من 5 ميغابايت."],
  [/Only jpg, png and webp/, "Photos can be JPG, PNG or WebP.", "الصور المقبولة: JPG وPNG وWebP فقط."],
];
const FALLBACK: Record<string, string[]> = {
  CONFLICT: ["This can't be done right now. Refresh the page and try again.", "لا يمكن تنفيذ ذلك الآن. حدّث الصفحة ثم حاول مرة أخرى."],
  INVALID: ["Some of the details are not right. Check them and try again.", "بعض المعلومات غير صحيحة. راجعها ثم حاول مرة أخرى."],
};
// Only the admin can do something about a database, so only the admin hears about it.
const DATABASE_DOWN = ["One of the databases is not answering right now.", "إحدى قواعد البيانات لا تستجيب الآن."];
const isDatabaseDown = (error, account) => error.code === "SERVICE_UNAVAILABLE" && account?.role === "ADMIN";

function useErrorText() {
  const { t } = useLanguage();
  const { account } = useSession();
  return (error) => {
    if (isDatabaseDown(error, account)) return t(...DATABASE_DOWN);
    const words = ERRORS[error.code] || MESSAGES.find(([sign]) => sign.test(error.message))?.slice(1) || FALLBACK[error.code];
    return words ? t(...words) : error.message;
  };
}

export function ErrorNote({ error, className = "" }: { error?: any; className?: string }) {
  const text = useErrorText();
  if (!error) return null;
  return (
    <p role="alert" className={`rounded-md border border-brand bg-brand-tint px-4 py-3 text-brand-dark ${className}`}>
      {text(error)}
    </p>
  );
}

/** A box in place of the content. `page` is for a box that is the whole page: its title becomes the page's heading. */
export function Empty({ title, children, page = false, role }: { title?: any; children?: ReactNode; page?: any; role?: any }) {
  const Title = page ? "h1" : "p";
  useTitle(page ? title : null);
  return (
    <div role={role} className="rounded-md border border-line px-6 py-10 text-center">
      <Title className={`font-title font-semibold ${page ? "text-2xl" : "text-lg"}`}>{title}</Title>
      {children && <div className="mt-2 flex flex-col items-center gap-4 text-soft">{children}</div>}
    </div>
  );
}

export function Loading() {
  const { t } = useLanguage();
  return (
    <p role="status" className="py-10 text-center text-soft">
      {t("Loading…", "جارٍ التحميل…")}
    </p>
  );
}

/** The page the visitor came from, or home when this page was opened directly. */
export function BackButton() {
  const { t } = useLanguage();
  const router = useRouter();
  return (
    <Button kind="outline" onClick={() => ((window as any).navigation?.canGoBack ? router.back() : router.push("/"))}>
      {t("Go back", "رجوع")}
    </Button>
  );
}

function LoadError({ error, reload, page }: { error?: any; reload?: any; page?: any }) {
  const { t } = useLanguage();
  const { account } = useSession();
  const text = useErrorText();
  const missing = error.code === "NOT_FOUND";
  const title = missing
    ? t("We couldn't find this", "لم نجد ما تبحث عنه")
    : page
      ? t("We couldn't load this page", "تعذّر تحميل هذه الصفحة")
      : t("We couldn't load this part", "تعذّر تحميل هذا القسم");
  return (
    <Empty page={page} role="alert" title={title}>
      <p>{missing ? t("It may have been removed, or the link may be wrong.", "ربما حُذف، أو أن الرابط غير صحيح.") : text(error)}</p>
      <div className="flex flex-wrap justify-center gap-3">
        {!["NOT_FOUND", "FORBIDDEN", "UNAUTHORIZED"].includes(error.code) && <Button onClick={reload}>{t("Try again", "حاول مرة أخرى")}</Button>}
        {isDatabaseDown(error, account) && (
          <Button kind="outline" href="/admin/health">
            {t("Open System health", "افتح حالة النظام")}
          </Button>
        )}
        {page && account && <BackButton />}
        {page && missing && <Button href="/">{t("Go to the home page", "إلى الصفحة الرئيسية")}</Button>}
      </div>
    </Empty>
  );
}

/** Shown above an answer that could not be refreshed. */
export function OutOfDate({ from, className = "" }: { from?: any; className?: string }) {
  const { t } = useLanguage();
  if (!from.data || !from.error) return null;
  return (
    <div role="alert" className={`flex flex-wrap items-center justify-between gap-3 rounded-md border border-brand bg-brand-tint px-4 py-3 ${className}`}>
      <p className="text-brand-dark">{t("We couldn't refresh this, so it may be out of date.", "تعذّر التحديث، فقد تكون هذه المعلومات قديمة.")}</p>
      <Button kind="outline" busy={from.loading} onClick={from.reload}>
        {t("Try again", "حاول مرة أخرى")}
      </Button>
    </div>
  );
}

/** Draws the answer of useApi(): loading, then an error with "Try again", or the data. `page` is for when nothing else is on the page. */
export function Loaded({ from, page = false, children }: { from?: any; page?: any; children?: (data: any) => ReactNode }) {
  if (from.data) {
    return (
      <>
        <OutOfDate from={from} className="mb-5" />
        {children?.(from.data)}
      </>
    );
  }
  if (from.error) return <LoadError error={from.error} reload={from.reload} page={page} />;
  return <Loading />;
}
