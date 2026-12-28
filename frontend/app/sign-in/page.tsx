"use client";

import { useRouter } from "next/navigation";
import { Field, Form } from "@/components/fields";
import { useLanguage, useSession } from "@/components/providers";
import { Page, TextLink } from "@/components/ui";
import { get } from "@/util/api";
import { homeOf } from "@/util/roles";

export default function SignInPage() {
  const { t } = useLanguage();
  const { signIn } = useSession();
  const router = useRouter();
  return (
    <Page title={t("Sign in", "تسجيل الدخول")}>
      <div className="max-w-md">
        <Form
          guard={false}
          submitLabel={t("Sign in", "تسجيل الدخول")}
          onSend={async ({ id }) => {
            const account = await get("/accounts/me", { accountId: id.trim() });
            signIn(account.id);
            router.replace(homeOf(account.role));
          }}
        >
          <Field
            label={t("Account ID", "معرّف الحساب")}
            hint={t("You got it when the account was created.", "حصلت عليه عند إنشاء الحساب.")}
            name="id"
            required
            pattern="\s*[A-Za-z0-9_\-]{1,64}\s*"
            title={t("Letters, numbers, - and _ only. It is not your email.", "أحرف إنجليزية وأرقام و- و_ فقط، وليس بريدك الإلكتروني.")}
            autoComplete="username"
            autoCapitalize="none"
            spellCheck={false}
            dir="ltr"
          />
        </Form>
        <p className="mt-8 border-t border-line pt-6">
          {t("New here?", "زائر جديد؟")} <TextLink href="/sign-up">{t("Create a visitor account", "أنشئ حساب زائر")}</TextLink>
        </p>
      </div>
    </Page>
  );
}
