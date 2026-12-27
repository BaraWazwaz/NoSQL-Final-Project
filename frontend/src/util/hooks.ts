"use client";

import { useCallback, useEffect, useState } from "react";
import type { Answer } from "@/types";
import { get } from "./api";

type State = { path: string | null; round: number; data: any; error: any };
const EMPTY: State = { path: null, round: 0, data: null, error: null };

/** Reads `path` and keeps the answer. Pass null to read nothing yet. After a failed reload `data` is still the last answer, next to `error`. */
export function useApi<T = any>(path: string | null | undefined): Answer<T> {
  const [answer, setAnswer] = useState<State>(EMPTY);
  const [round, setRound] = useState(0);

  useEffect(() => {
    if (!path) return;
    let current = true;
    get(path, { fresh: round > 0 }).then(
      (data) => current && setAnswer({ path, round, data, error: null }),
      (error) => {
        if (!current) return;
        const temporary = error.status === 0 || error.status >= 500;
        setAnswer((old) => ({ path, round, error, data: temporary && old.path === path ? old.data : null }));
      },
    );
    return () => {
      current = false;
    };
  }, [path, round]);

  const reload = useCallback(() => {
    setAnswer((old) => (old.data ? old : EMPTY));
    setRound((n) => n + 1);
  }, []);

  const arrived = answer.path === path;
  return {
    data: arrived ? answer.data : null,
    error: arrived ? answer.error : null,
    loading: Boolean(path) && !(arrived && answer.round === round),
    reload,
  };
}

/** For buttons: `run(work)` waits for the work, remembers its error and blocks a second click meanwhile. */
export function useAction() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<any>(null);
  const run = async (work: () => any) => {
    if (busy) return;
    setBusy(true);
    setError(null);
    try {
      return await work();
    } catch (problem) {
      setError(problem);
    } finally {
      setBusy(false);
    }
  };
  return { run, busy, error, clear: () => setError(null) };
}

/** Waits until the typing stops before giving the new value. */
export function useDebounced<T>(value: T, delay = 350) {
  const [settled, setSettled] = useState(value);
  useEffect(() => {
    const timer = setTimeout(() => setSettled(value), delay);
    return () => clearTimeout(timer);
  }, [value, delay]);
  return settled;
}

/** The current time, refreshed every `everyMs`. */
export function useNow(everyMs = 1000) {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const timer = setInterval(() => setNow(Date.now()), everyMs);
    return () => clearInterval(timer);
  }, [everyMs]);
  return now;
}
