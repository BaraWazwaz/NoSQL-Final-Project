"use client";

import { useState } from "react";
import { post, put } from "@/util/api";
import { useApi } from "@/util/hooks";
import { BilingualField, Field, Form, PhotosField, PickMany } from "./fields";
import { useLanguage } from "./providers";
import { Button } from "./ui";

/** Creates or edits a site, or a guesthouse (`api="/guesthouses"`), which also has services. */
export default function PlaceForm({ api, place, backTo, onSaved, showSaved }: { api?: any; place?: any; backTo?: any; onSaved?: (...args: any[]) => any; showSaved?: any }) {
  const { t } = useLanguage();
  const sites = useApi("/sites");
  const houses = useApi("/guesthouses");
  const [nearbySites, setNearbySites] = useState(place?.nearby_sites.map(({ id }) => id) || []);
  const [nearbyHouses, setNearbyHouses] = useState(place?.nearby_guesthouses.map(({ id }) => id) || []);
  const [photos, setPhotos] = useState(place?.photos.map(({ url }) => url) || []);
  const [services, setServices] = useState(place?.services || []);
  const isHouse = api === "/guesthouses";
  const others = (from) => (from.data || []).filter(({ id }) => id !== place?.id);

  const send = async (fields) => {
    const body = { ...fields, nearby_site_ids: nearbySites, nearby_guesthouse_ids: nearbyHouses, photo_urls: photos };
    if (isHouse) {
      // The API pairs the two lists by position, so every service is sent in both languages.
      const written = services.filter(({ en, ar }) => en?.trim() || ar?.trim());
      body.services_en = written.map(({ en, ar }) => en?.trim() || ar.trim());
      body.services_ar = written.map(({ en, ar }) => ar?.trim() || en.trim());
    }
    onSaved?.(place ? await put(`${api}/${place.id}`, body) : await post(api, body));
  };

  return (
    <Form
      submitLabel={place ? t("Save changes", "حفظ التغييرات") : t("Create", "إنشاء")}
      onSend={send}
      showSaved={showSaved}
      extra={
        <Button kind="outline" href={backTo}>
          {t("Go back", "رجوع")}
        </Button>
      }
    >
      <BilingualField label={t("Name", "الاسم")} name="name" value={place?.name} required maxLength={120} />
      <BilingualField label={t("Description", "الوصف")} name="description" value={place?.description} required rows={4} maxLength={4000} />
      <Field
        label={t("City", "المدينة")}
        hint={t("Write both languages: بيت لحم / Bethlehem", "اكتبها باللغتين: بيت لحم / Bethlehem")}
        name="city"
        required
        maxLength={80}
        defaultValue={place?.city}
      />
      <div className="grid gap-4 sm:grid-cols-2">
        <Field label={t("Latitude", "خط العرض")} name="lat" type="number" step="any" min={-90} max={90} required defaultValue={place?.location.lat} dir="ltr" hint={t("Example: 31.7043. Right-click the place on Google Maps to copy it.", "مثال: 31.7043. انقر بالزر الأيمن على المكان في خرائط Google لنسخه.")} />
        <Field label={t("Longitude", "خط الطول")} name="lng" type="number" step="any" min={-180} max={180} required defaultValue={place?.location.lng} dir="ltr" hint={t("Example: 35.2024", "مثال: 35.2024")} />
      </div>
      {isHouse && <Services value={services} onChange={setServices} />}
      <PickMany label={t("Nearby sites, optional", "مواقع قريبة، اختيارية")} options={others(sites)} value={nearbySites} onChange={setNearbySites} />
      <PickMany label={t("Nearby guesthouses, optional", "بيوت ضيافة قريبة، اختيارية")} options={others(houses)} value={nearbyHouses} onChange={setNearbyHouses} />
      <PhotosField label={t("Photos, optional", "الصور، اختيارية")} value={photos} onChange={setPhotos} artId={place?.id} />
    </Form>
  );
}

function Services({ value, onChange }: { value?: any; onChange?: (...args: any[]) => any }) {
  const { t } = useLanguage();
  const change = (index, language, text) => onChange?.(value.map((service, i) => (i === index ? { ...service, [language]: text } : service)));
  return (
    <fieldset>
      <legend className="mb-2 font-semibold">{t("Services, optional", "الخدمات، اختيارية")}</legend>
      <div className="flex flex-col gap-3">
        {value.map((service, i) => (
          <div key={i} className="grid grid-cols-2 gap-3 max-sm:border-b max-sm:border-line max-sm:pb-3 sm:grid-cols-[1fr_1fr_auto]">
            <input
              aria-label={t(`Service ${i + 1} in English`, `الخدمة ${i + 1} بالإنجليزية`)}
              placeholder="Breakfast"
              maxLength={80}
              dir="ltr"
              value={service.en || ""}
              onChange={(event) => change(i, "en", event.target.value)}
              className="field"
            />
            <input
              aria-label={t(`Service ${i + 1} in Arabic`, `الخدمة ${i + 1} بالعربية`)}
              placeholder="إفطار"
              maxLength={80}
              dir="rtl"
              value={service.ar || ""}
              onChange={(event) => change(i, "ar", event.target.value)}
              className="field"
            />
            <Button kind="outline" className="max-sm:justify-self-start" aria-label={t(`Remove service ${i + 1}`, `إزالة الخدمة ${i + 1}`)} onClick={() => onChange?.(value.filter((_, other) => other !== i))}>
              {t("Remove", "إزالة")}
            </Button>
          </div>
        ))}
        {value.length < 30 && (
          <Button kind="outline" className="self-start" onClick={() => onChange?.([...value, { en: "", ar: "" }])}>
            {t("Add a service", "إضافة خدمة")}
          </Button>
        )}
      </div>
    </fieldset>
  );
}
