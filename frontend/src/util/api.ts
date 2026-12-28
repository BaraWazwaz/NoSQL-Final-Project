// Every call to the backend goes through here.

import { accountStore } from "./storage";

export const API_URL = (process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000").replace(/\/$/, "");
const TIMEOUT_MS = 20000;

export class ApiError extends Error {
  status: number;
  code: string;
  details: Record<string, any>;

  constructor(status: number, code: string, message: string, details?: Record<string, any>) {
    super(message);
    this.status = status; // 0 when no answer arrived
    this.code = code;
    this.details = details || {};
  }
}

/** Turns { name_en: "Battir", site_ids: ["a", "b"] } into form fields. Empty values are left out. */
function toForm(fields: Record<string, any>) {
  const form = new FormData();
  for (const [name, value] of Object.entries(fields)) {
    for (const item of Array.isArray(value) ? value : [value]) {
      if (item !== undefined && item !== null && item !== "") form.append(name, item);
    }
  }
  return form;
}

/** Turns { city: "Jericho", q: "" } into "?city=Jericho". */
export function query(params: Record<string, string | undefined | null>) {
  const search = new URLSearchParams();
  for (const [name, value] of Object.entries(params)) if (value) search.set(name, value);
  const text = search.toString();
  return text ? `?${text}` : "";
}

type Options = { form?: Record<string, any>; headers?: Record<string, string>; accountId?: string };

async function request(method: string, path: string, { form, headers, accountId }: Options = {}) {
  const account = accountId ?? accountStore.get();
  let response;
  try {
    response = await fetch(API_URL + path, {
      method,
      headers: { ...(account && { "X-Account-Id": account }), ...headers },
      body: form && toForm(form),
      signal: AbortSignal.timeout(TIMEOUT_MS),
    });
  } catch {
    throw new ApiError(0, "NETWORK", "The server did not answer");
  }
  if (response.status === 204) return null;
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    const error = body?.error;
    throw new ApiError(response.status, error?.code || "ERROR", error?.message || "Something went wrong", error?.details);
  }
  return body;
}

// The same page asked for twice at once is one request (it also keeps the view counters right).
// `fresh` always asks again: after a change, a request that is already on its way may bring the old answer.
const running = new Map<string, Promise<any>>();

export function get(path: string, { fresh = false, ...options }: Options & { fresh?: boolean } = {}): Promise<any> {
  const key = `${options.accountId ?? accountStore.get()} ${path}`;
  if (fresh || !running.has(key)) {
    const asked: Promise<any> = request("GET", path, options).finally(() => running.get(key) === asked && running.delete(key));
    running.set(key, asked);
  }
  return running.get(key)!;
}

export const post = (path: string, form?: Record<string, any>, options?: Options): Promise<any> => request("POST", path, { form, ...options });
export const put = (path: string, form?: Record<string, any>): Promise<any> => request("PUT", path, { form });
export const patch = (path: string, form?: Record<string, any>, options?: Options): Promise<any> => request("PATCH", path, { form, ...options });
export const remove = (path: string): Promise<any> => request("DELETE", path);
