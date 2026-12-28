"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { BilingualField, Form, PhotosField, PickMany } from "@/components/fields";
import fresh from "@/components/fresh";
import InterestsField from "@/components/interests-field";
import { sourceOf } from "@/components/photo";
import { useLanguage, useSession } from "@/components/providers";
import { Loaded } from "@/components/states";
import { Button, Page } from "@/components/ui";
import { patch } from "@/util/api";
import { useApi } from "@/util/hooks";
import { ROLE_NAMES } from "@/util/roles";

function ProfilePage() {
  const { t } = useLanguage();
  const { account, signOut, reload } = useSession();
  const router = useRouter();
  const [interests, setInterests] = useState(account.interests || []);
  const [expertise, setExpertise] = useState((account.expertise || []).map((site) => site.id));
  const [photo, setPhoto] = useState<string[]>(account.pfp && sourceOf(account.pfp) ? [account.pfp.url] : []);
  const guide = account.role === "GUIDE";
  const visitor = account.role === "VISITOR";
  const sites = useApi(guide ? "/sites" : null);

  const send = async (fields) => {
    if ((account.bio?.en || account.bio?.ar) && !fields.bio_en.trim() && !fields.bio_ar.trim()) {
      throw new Error(t("The text about you can be changed but not emptied.", "يمكن تغيير النبذة عنك، لكن لا يمكن تركها فارغة."));
    }
    await patch(`/accounts/${account.id}`, {
      ...fields,
      pfp_url: photo[0],
      interests: visitor ? interests : undefined,
      expertise_site_ids: guide ? expertise : undefined,
    });
    reload();
  };
  // The API reads an empty text or list as "no change", so the last one cannot be taken away.
  const emptied = (visitor && account.interests.length > 0 && !interests.length) || (guide && (account.expertise?.length ?? 0) > 0 && !expertise.length);

  return (
    <Page
      title={t("My profile", "ملفي الشخصي")}
      actions={
        <Button
          kind="outline"
          onClick={() => {
            signOut();
            router.replace("/sign-in");
          }}
        >
          {t("Sign out", "تسجيل الخروج")}
        </Button>
      }
    >
      <dl className="mb-8 grid max-w-3xl gap-4 rounded-md bg-olive-tint p-5 sm:grid-cols-3">
        {[
          [t("Account ID", "معرّف الحساب"), account.id],
          [t("Email", "البريد الإلكتروني"), account.email],
          [t("Role", "الدور"), t(...ROLE_NAMES[account.role])],
        ].map(([name, value]) => (
          <div key={name}>
            <dt className="text-sm text-soft">{name}</dt>
            <dd className="font-semibold wrap-anywhere">
              <bdi>{value}</bdi>
            </dd>
          </div>
        ))}
      </dl>
      <Form submitLabel={t("Save changes", "حفظ التغييرات")} onSend={send} disabled={emptied} showSaved>
        <BilingualField label={t("Name", "الاسم")} name="name" value={account.name} required maxLength={120} />
        {(visitor || guide) && (
          <>
            <BilingualField label={t("About you", "نبذة عنك")} name="bio" value={account.bio} rows={4} maxLength={2000} />
            <PhotosField label={t("Photo", "الصورة")} value={photo} onChange={setPhoto} max={1} artId={account.id} />
          </>
        )}
        {visitor && <InterestsField value={interests} onChange={setInterests} />}
        {guide && <Loaded from={sites}>{(list) => <PickMany label={t("Sites you know", "المواقع التي تعرفها")} options={list} value={expertise} onChange={setExpertise} />}</Loaded>}
        {emptied && <p className="text-brand">{t("Keep at least one; an empty list is not saved.", "أبقِ خيارًا واحدًا على الأقل، فالقائمة الفارغة لا تُحفظ.")}</p>}
      </Form>
    </Page>
  );
}

export default fresh(ProfilePage);
