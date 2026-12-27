"use client";

import { useState } from "react";
import { Field } from "@/components/fields";
import { Avatar } from "@/components/photo";
import { useLanguage, useSession } from "@/components/providers";
import { Empty, Loaded } from "@/components/states";
import { Button, Page, Table } from "@/components/ui";
import { query } from "@/util/api";
import { useApi } from "@/util/hooks";
import { ROLE_NAMES } from "@/util/roles";

export default function AccountsPage() {
  const { t, pick } = useLanguage();
  const { account } = useSession();
  const [role, setRole] = useState("");
  const accounts = useApi(`/accounts${query({ role })}`);
  return (
    <Page
      title={t("Accounts", "الحسابات")}
      actions={account.role === "ADMIN" && <Button href="/desk/accounts/new">{t("New staff account", "حساب موظف جديد")}</Button>}
    >
      <Field
        className="mb-7 max-w-sm"
        label={t("Role", "الدور")}
        value={role}
        onChange={(event) => setRole(event.target.value)}
        options={[
          { value: "", label: t("Every role", "كل الأدوار") },
          ...Object.entries(ROLE_NAMES).map(([value, label]) => ({ value, label: t(...label) })),
        ]}
      />
      <Loaded from={accounts}>
        {(list) =>
          list.length ? (
            <Table head={[t("Name", "الاسم"), t("Role", "الدور"), t("Account ID", "معرّف الحساب")]}>
              {list.map((person) => (
                <tr key={person.id}>
                  <td>
                    <span className="flex items-center gap-3 font-semibold">
                      <Avatar person={person} className="size-10 text-sm" />
                      {pick(person.name)}
                    </span>
                  </td>
                  <td>{t(...ROLE_NAMES[person.role])}</td>
                  <td>
                    <bdi className="text-soft">{person.id}</bdi>
                  </td>
                </tr>
              ))}
            </Table>
          ) : (
            <Empty title={t("No accounts with this role", "لا توجد حسابات بهذا الدور")} />
          )
        }
      </Loaded>
    </Page>
  );
}
