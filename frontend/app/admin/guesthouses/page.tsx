"use client";

import ManageList from "@/components/manage-list";
import { useLanguage } from "@/components/providers";

export default function ManageGuesthousesPage() {
  const { t } = useLanguage();
  return (
    <ManageList
      title={t("Manage guesthouses", "إدارة بيوت الضيافة")}
      newLabel={t("New guesthouse", "بيت ضيافة جديد")}
      api="/guesthouses"
      base="/admin/guesthouses"
    />
  );
}
