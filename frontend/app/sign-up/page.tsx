"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import AccountId from "@/components/account-id";
import { BilingualField, Field, FileButton, Form } from "@/components/fields";
import fresh from "@/components/fresh";
import InterestsField from "@/components/interests-field";
import { useLanguage, useSession } from "@/components/providers";
import { Button, Page, TextLink } from "@/components/ui";
import { patch, post } from "@/util/api";

function SignUpPage() {
  const { t } = useLanguage();
  const { signIn } = useSession();
  const router = useRouter();
  const [interests, setInterests] = useState([]);
  const [photoName, setPhotoName] = useState("");
  const [created, setCreated] = useState<any>(null);

  if (created) {
    return (
      <Page title={t("Your account is ready", "حسابك جاهز")}>
        <div className="flex max-w-xl flex-col items-start gap-5">
          <p>{t("Keep this account ID. You need it to sign in next time.", "احتفظ بمعرّف الحساب هذا، فستحتاجه عند الدخول في المرة القادمة.")}</p>
          <AccountId id={created.id} />
          {created.photoFailed && (
            <p className="text-soft">{t("The photo was not saved. You can add it on your profile.", "لم تُحفظ الصورة. يمكنك إضافتها من ملفك الشخصي.")}</p>
          )}
          <Button
            onClick={() => {
              signIn(created.id);
              router.replace("/");
            }}
          >
            {t("Start exploring", "ابدأ الاستكشاف")}
          </Button>
        </div>
      </Page>
    );
  }

  const send = async ({ photo, ...fields }) => {
    const account = await post("/accounts/visitors", { ...fields, interests });
    let photoFailed = false;
    if (photo?.size) {
      // Uploading needs an account, so the photo follows once the account exists.
      try {
        const as = { accountId: account.id };
        const { url } = await post("/photos", { file: photo }, as);
        await patch(`/accounts/${account.id}`, { pfp_url: url }, as);
      } catch {
        photoFailed = true;
      }
    }
    setCreated({ id: account.id, photoFailed });
  };

  return (
    <Page title={t("Create a visitor account", "إنشاء حساب زائر")}>
      <Form submitLabel={t("Create account", "إنشاء الحساب")} onSend={send}>
        <BilingualField label={t("Name", "الاسم")} name="name" required maxLength={120} />
        <Field label={t("Email", "البريد الإلكتروني")} name="email" type="email" required maxLength={120} autoComplete="email" dir="ltr" />
        <InterestsField value={interests} onChange={setInterests} />
        <BilingualField label={t("About you, optional", "نبذة عنك، اختيارية")} name="bio" rows={3} maxLength={2000} />
        <fieldset>
          <legend className="mb-2 font-semibold">{t("Photo, optional", "صورة، اختيارية")}</legend>
          <FileButton name="photo" onChange={(event) => setPhotoName(event.target.files[0]?.name || "")}>
            {photoName ? t("Change photo", "تغيير الصورة") : t("Add a photo", "إضافة صورة")}
          </FileButton>
          <p role="status" className="mt-2 text-sm text-soft wrap-anywhere">
            {photoName ? <bdi>{photoName}</bdi> : t("JPG, PNG or WebP, up to 5 MB.", "صورة JPG أو PNG أو WebP حتى 5 ميغابايت.")}
          </p>
        </fieldset>
      </Form>
      <p className="mt-8 max-w-3xl border-t border-line pt-6">
        {t("Already have an account?", "لديك حساب؟")} <TextLink href="/sign-in">{t("Sign in", "تسجيل الدخول")}</TextLink>
      </p>
    </Page>
  );
}

export default fresh(SignUpPage);
