"use client";

import { createContext, useContext, useEffect, useMemo, useSyncExternalStore, type ReactNode } from "react";
import type { Account, Language, Text, Translate } from "@/types";
import { useApi } from "@/util/hooks";
import { accountStore, languageStore } from "@/util/storage";
import { Splash } from "./states";

type LanguageValue = {
  language: Language;
  t: Translate;
  pick: (text?: Text | null) => string;
  setLanguage: (language: Language) => void;
};
type SessionValue = {
  accountId: string;
  account: Account;
  error: any;
  reload: () => void;
  signIn: (id: string) => void;
  signOut: () => void;
};

// Both are always provided: nothing is drawn before the language and the account are known.
const LanguageContext = createContext<LanguageValue>(null as never);
const SessionContext = createContext<SessionValue>(null as never);

/** `t("Sites", "المواقع")` gives the words of the chosen language; `pick({ en, ar })` does it for texts from the API. */
export const useLanguage = () => useContext(LanguageContext);

/** The signed-in account, plus signIn(id) and signOut(). */
export const useSession = () => useContext(SessionContext);

const onServer = () => null;

export default function Providers({ children }: { children: ReactNode }) {
  const savedLanguage = useSyncExternalStore(languageStore.subscribe, languageStore.get, onServer);
  const accountId = useSyncExternalStore(accountStore.subscribe, accountStore.get, onServer);
  // The server cannot know the language or the account, so it only draws the splash.
  if (savedLanguage === null || accountId === null) return <Splash />;
  return (
    <LanguageProvider language={savedLanguage === "ar" ? "ar" : "en"}>
      <SessionProvider key={accountId} accountId={accountId}>
        {children}
      </SessionProvider>
    </LanguageProvider>
  );
}

function LanguageProvider({ language, children }: { language: Language; children: ReactNode }) {
  useEffect(() => {
    document.documentElement.lang = language;
    document.documentElement.dir = language === "ar" ? "rtl" : "ltr";
  }, [language]);

  const value = useMemo(
    () => ({
      language,
      t: (english: string, arabic: string) => (language === "ar" ? arabic : english),
      pick: (text?: Text | null) => (language === "ar" ? text?.ar || text?.en : text?.en || text?.ar) || "",
      setLanguage: languageStore.set,
    }),
    [language],
  );
  return <LanguageContext value={value}>{children}</LanguageContext>;
}

function SessionProvider({ accountId, children }: { accountId: string; children: ReactNode }) {
  const me = useApi(accountId ? "/accounts/me" : null);
  const value = {
    accountId,
    account: me.data as Account,
    error: me.error,
    reload: me.reload,
    signIn: accountStore.set,
    signOut: () => accountStore.set(""),
  };
  return <SessionContext value={value}>{children}</SessionContext>;
}
