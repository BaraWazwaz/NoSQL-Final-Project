"use client";

import { useCallback, useEffect, useState } from "react";
import { get } from "./api";

const EMPTY = { path: null, data: null, error: null };

/** Reads `path` and keeps the answer. Pass null to read nothing yet. */
export function useApi(path) {
  const [answer, setAnswer] = useState(EMPTY);
  const [round, setRound] = useState(0);

  useEffect(() => {
    if (!path) return;
    let current = true;
    get(path, { fresh: round > 0 }).then(
      (data) => current && setAnswer({ path, data, error: null }),
      (error) => current && setAnswer({ path, data: null, error }),
    );
    return () => {
      current = false;
    };
  }, [path, round]);

  const reload = useCallback(() => {
    setAnswer((old) => (old.error ? EMPTY : old));
    setRound((n) => n + 1);
  }, []);

  const arrived = answer.path === path;
  return {
    data: arrived ? answer.data : null,
    error: arrived ? answer.error : null,
    loading: Boolean(path) && !arrived,
    reload,
  };
}

/** For buttons: `run(work)` waits for the work, remembers its error and blocks a second click meanwhile. */
export function useAction() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  const run = async (work) => {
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
export function useDebounced(value, delay = 350) {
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
