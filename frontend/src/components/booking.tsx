"use client";

import { useEffect, useRef } from "react";
import { useRouter } from "next/navigation";
import { post } from "@/util/api";
import { useAction, useNow } from "@/util/hooks";
import { useLanguage } from "./providers";

/**
 * Sends a booking. One Idempotency-Key belongs to one attempt: it is made when the attempt starts and sent again on every
 * retry until the server really answers, so a dropped connection or a double click can never book twice.
 */
export function useBooking() {
  const router = useRouter();
  const action = useAction();
  const attempt = useRef<{ path: string; key: string } | null>(null);

  const book = (path: string) =>
    action.run(async () => {
      if (attempt.current?.path !== path) attempt.current = { path, key: crypto.randomUUID() };
      try {
        const booking = await post(path, undefined, { headers: { "Idempotency-Key": attempt.current!.key } });
        attempt.current = null;
        router.push(`/bookings/${booking.id}`);
      } catch (error: any) {
        const answered = error.status > 0 && error.status < 500;
        if (answered) attempt.current = null;
        // The first request went through and only its answer was lost.
        if (error.code === "DUPLICATE_REQUEST") router.push("/bookings");
        else throw error;
      }
    });

  return { book, busy: action.busy, error: action.error };
}

/** "18:42" left to pay. When the time is over it calls `onEnd` every few seconds, until the server has released the booking. */
export function Countdown({ until, onEnd }: { until?: any; onEnd?: (...args: any[]) => any }) {
  const { t } = useLanguage();
  const seconds = Math.max(0, Math.ceil((Date.parse(until) - useNow()) / 1000));
  const over = seconds === 0;
  useEffect(() => {
    if (!over) return;
    onEnd?.();
    const timer = setInterval(() => onEnd?.(), 3000);
    return () => clearInterval(timer);
  }, [over, onEnd]);
  if (over) return <span>{t("The time to pay is over", "انتهت مهلة الدفع")}</span>;
  const clock = `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
  return (
    <span>
      {t("Time left to pay:", "الوقت المتبقي للدفع:")}{" "}
      <bdi dir="ltr" className="font-semibold tabular-nums">
        {clock}
      </bdi>
    </span>
  );
}
