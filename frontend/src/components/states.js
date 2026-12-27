"use client";

import { Button } from "./ui";
import { useLanguage } from "./providers";

/** Shown before the browser knows the language, so it has no words. */
export function Splash() {
  return (
    <div className="flex min-h-dvh flex-col bg-white" aria-busy="true">
      <div className="h-16 bg-brand" />
      <div className="stitch" />
    </div>
  );
}

const ARABIC_ERRORS = {
  NETWORK: "الخادم لا يستجيب. تأكد من الاتصال ثم حاول مرة أخرى.",
  SERVICE_UNAVAILABLE: "إحدى قواعد البيانات لا تعمل الآن. حاول مرة أخرى بعد قليل.",
  UNAUTHORIZED: "هذا الحساب غير معروف.",
  FORBIDDEN: "لا يملك هذا الحساب صلاحية هذا الإجراء.",
  NOT_FOUND: "لم نجد ما تبحث عنه.",
  CAPACITY_EXCEEDED: "لا توجد أماكن متاحة.",
  DUPLICATE_BOOKING: "لديك مقعد في هذه الجولة بالفعل.",
  BOOKING_EXPIRED: "انتهت مهلة الدفع. يمكنك الحجز من جديد.",
  INVALID_TRANSITION: "تغيّرت حالة هذا الحجز. حدّث الصفحة.",
};
// CONFLICT and INVALID cover many cases, so these go by the server's words.
const ARABIC_MESSAGES = [
  [/email already exists/, "يوجد حساب بهذا البريد الإلكتروني."],
  [/used by a tour/, "لا يمكن حذف هذا الموقع لأن جولة تزوره."],
  [/Guesthouse has bookings/, "لا يمكن حذف بيت الضيافة لأن عليه حجوزات."],
  [/room has active bookings/, "لا يمكن حذف الغرفة لأن عليها حجوزات قائمة."],
  [/cannot be booked/, "لم يعد الحجز متاحًا في هذه الجولة."],
  [/already started/, "لا يمكن الإلغاء بعد البداية."],
  [/already reviewed/, "كتبت تقييمًا لهذا من قبل. يمكنك تعديله."],
  [/start in the future|must be in the future/, "اختر موعدًا في المستقبل."],
  [/ends_at must be after/, "يجب أن تكون النهاية بعد البداية."],
  [/available_to is before/, "يجب أن تكون آخر ليلة بعد أول ليلة."],
];
const ARABIC_FALLBACK = {
  CONFLICT: "لا يمكن تنفيذ ذلك الآن. حدّث الصفحة ثم حاول مرة أخرى.",
  INVALID: "بعض المعلومات غير صحيحة. راجعها ثم حاول مرة أخرى.",
};
const ENGLISH_ERRORS = {
  NETWORK: "The server is not answering. Check the connection and try again.",
  SERVICE_UNAVAILABLE: "One of the databases is not answering right now. Try again in a moment.",
};

export function useErrorText() {
  const { language } = useLanguage();
  return (error) =>
    language === "ar"
      ? ARABIC_ERRORS[error.code] || ARABIC_MESSAGES.find(([words]) => words.test(error.message))?.[1] || ARABIC_FALLBACK[error.code] || error.message
      : ENGLISH_ERRORS[error.code] || error.message;
}

export function ErrorNote({ error, className = "" }) {
  const text = useErrorText();
  if (!error) return null;
  return (
    <p role="alert" className={`rounded-md border border-brand bg-brand-tint px-4 py-3 text-brand-dark ${className}`}>
      {text(error)}
    </p>
  );
}

export function Empty({ title, children }) {
  return (
    <div className="rounded-md border border-line px-6 py-10 text-center">
      <p className="font-title text-lg font-semibold">{title}</p>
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

/** Draws the answer of useApi(): loading, then an error with "Try again", or the data. */
export function Loaded({ from, children }) {
  const { t } = useLanguage();
  if (from.error) {
    return (
      <div className="flex flex-col items-start gap-4 py-6">
        <ErrorNote error={from.error} className="w-full" />
        {from.error.status !== 404 && from.error.status !== 403 && (
          <Button kind="outline" onClick={from.reload}>
            {t("Try again", "حاول مرة أخرى")}
          </Button>
        )}
      </div>
    );
  }
  if (!from.data) return <Loading />;
  return children(from.data);
}
