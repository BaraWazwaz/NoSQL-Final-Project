"use client";

import { useState } from "react";
import { Field } from "@/components/fields";
import { Avatar } from "@/components/photo";
import { useLanguage, useSession } from "@/components/providers";
import ShowMore from "@/components/show-more";
import { Empty, Loaded } from "@/components/states";
import { Button, Page, Table } from "@/components/ui";
import { query } from "@/util/api";
import { useApi } from "@/util/hooks";
import { ROLE_NAMES } from "@/util/roles";

export default function AccountsPage() {
  const { t, pick } = useLanguage();
  const { account } = useSession();
  const [role, setRole] = useState("");
  const [words, setWords] = useState("");
  const accounts = useApi(`/accounts${query({ role })}`);
  return (
    <Page
      title={t("Accounts", "الحسابات")}
      actions={account.role === "ADMIN" && <Button href="/desk/accounts/new">{t("New staff account", "حساب موظف جديد")}</Button>}
    >
      <div className="mb-7 grid max-w-2xl gap-4 sm:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
      <Field type="search" label={t("Name or id", "الاسم أو المعرّف")} maxLength={80} value={words} onChange={(event) => setWords(event.target.value)} />
      <Field
        label={t("Role", "الدور")}
        value={role}
        onChange={(event) => setRole(event.target.value)}
        options={[
          { value: "", label: t("All roles", "كل الأدوار") },
          ...Object.entries(ROLE_NAMES).map(([value, label]) => ({ value, label: t(...label) })),
        ]}
      />
      </div>
      <Loaded from={accounts}>
        {(all) => {
          const wanted = words.trim().toLowerCase();
          const list = all.filter((person) => [person.name.en, person.name.ar, person.id].some((text) => text?.toLowerCase().includes(wanted)));
          return list.length ? (
            <ShowMore key={`${role}${wanted}`} list={list} step={25}>
              {(shown) => (
            <Table wide={false} label={t("Accounts", "الحسابات")} head={[t("Name", "الاسم"), t("Role", "الدور")]}>
              {shown.map((person) => (
                <tr key={person.id}>
                  <td>
                    <span className="flex items-center gap-3 font-semibold">
                      <Avatar person={person} className="size-10 text-sm" />
                      <span className="min-w-0">
                        <span className="block">{pick(person.name)}</span>
                        <bdi className="block text-sm font-normal text-soft wrap-anywhere">{person.id}</bdi>
                      </span>
                    </span>
                  </td>
                  <td>{t(...ROLE_NAMES[person.role])}</td>
                </tr>
              ))}
            </Table>
              )}
            </ShowMore>
          ) : (
            <Empty title={t("No accounts match", "لا توجد حسابات مطابقة")} />
          );
        }}
      </Loaded>
    </Page>
  );
}
