"use client";

import ManageList from "@/components/manage-list";
import { useLanguage } from "@/components/providers";

export default function ManageSitesPage() {
  const { t } = useLanguage();
  return <ManageList title={t("Manage sites", "إدارة المواقع")} newLabel={t("New site", "موقع جديد")} api="/sites" base="/admin/sites" />;
}
