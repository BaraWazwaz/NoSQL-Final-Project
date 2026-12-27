"use client";

import { useState } from "react";
import { BilingualField, Field, Form, PhotosField, PickMany } from "@/components/fields";
import fresh from "@/components/fresh";
import { useLanguage, useSession } from "@/components/providers";
import { Empty } from "@/components/states";
import { Button, Page } from "@/components/ui";
import { post } from "@/util/api";
import { useApi } from "@/util/hooks";
import { ROLE_NAMES } from "@/util/roles";

const PATHS = { GUIDE: "/accounts/guides", DESK: "/accounts/desk", ANALYST: "/accounts/analysts", ADMIN: "/accounts/admins" };

function NewAccountPage() {
  const { t, pick } = useLanguage();
  const { account } = useSession();
  const [role, setRole] = useState("GUIDE");
  const [expertise, setExpertise] = useState([]);
  const [photo, setPhoto] = useState([]);
  const [created, setCreated] = useState(null);
  const sites = useApi("/sites");
  const guide = role === "GUIDE";

  if (account.role !== "ADMIN") {
    return (
      <Page title={t("New staff account", "حساب موظف جديد")}>
        <Empty title={t("Only an admin can create staff accounts", "يمكن للمدير فقط إنشاء حسابات الموظفين")} />
      </Page>
    );
  }
  if (created) {
    return (
      <Page title={t("Account created", "تم إنشاء الحساب")}>
        <div className="flex max-w-xl flex-col items-start gap-5">
          <p>
            {t(`Give ${pick(created.name)} this account ID to sign in.`, `أعطِ ${pick(created.name)} معرّف الحساب هذا لتسجيل الدخول.`)}
          </p>
          <p dir="ltr" className="w-full rounded-md bg-olive-tint p-4 text-center text-xl font-semibold wrap-anywhere select-all">
            {created.id}
          </p>
          <Button href="/desk/accounts" onClick={() => setCreated(null)}>
            {t("Back to accounts", "العودة إلى الحسابات")}
          </Button>
        </div>
      </Page>
    );
  }

  return (
    <Page title={t("New staff account", "حساب موظف جديد")}>
      <Form
        submitLabel={t("Create account", "إنشاء الحساب")}
        extra={
          <Button kind="outline" href="/desk/accounts">
            {t("Go back", "رجوع")}
          </Button>
        }
        onSend={async (fields) => {
          const extra = guide ? { expertise_site_ids: expertise, pfp_url: photo[0] } : {};
          setCreated(await post(PATHS[role], { ...fields, ...extra }));
          setExpertise([]);
          setPhoto([]);
        }}
      >
        <Field
          className="max-w-sm"
          label={t("Role", "الدور")}
          value={role}
          onChange={(event) => setRole(event.target.value)}
          options={Object.keys(PATHS).map((value) => ({ value, label: t(...ROLE_NAMES[value]) }))}
        />
        <BilingualField label={t("Name", "الاسم")} name="name" required maxLength={120} />
        <Field label={t("Email", "البريد الإلكتروني")} name="email" type="email" required maxLength={120} dir="ltr" />
        {guide && (
          <>
            <BilingualField label={t("About the guide", "نبذة عن المرشد")} name="bio" rows={3} maxLength={2000} />
            <PickMany label={t("Sites this guide knows", "المواقع التي يعرفها")} options={sites.data || []} value={expertise} onChange={setExpertise} />
            <PhotosField label={t("Photo", "الصورة")} value={photo} onChange={setPhoto} max={1} />
          </>
        )}
      </Form>
    </Page>
  );
}

export default fresh(NewAccountPage);
