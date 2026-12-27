// Shapes of what the backend answers; only the fields the pages read are listed.

export type Role = "VISITOR" | "GUIDE" | "DESK" | "ANALYST" | "ADMIN";
export type Text = { ar?: string | null; en?: string | null };
export type Photo = { url: string; caption?: Text | null; width?: number | null; height?: number | null };

export type Account = {
  id: string;
  role: Role;
  name: Text;
  email: string;
  bio?: Text | null;
  pfp?: Photo | null;
  interests: string[];
  expertise?: { id: string; name: Text }[];
};

/** The answer of a page read: `data` is null until it arrives. */
export type Answer<T = any> = { data: T | null; error: any; loading: boolean; reload: () => void };

export type Language = "en" | "ar";
/** `t("Sites", "المواقع")`; `t(...pair)` works for a stored [english, arabic] pair. */
export type Translate = { (english: string, arabic: string): string; (...pair: string[]): string };
