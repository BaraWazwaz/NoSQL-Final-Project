"use client";

import { useState } from "react";
import { post, put } from "@/util/api";
import { toDateTimeInput } from "@/util/format";
import { useApi } from "@/util/hooks";
import { BilingualField, Field, Form, PhotosField, PickMany } from "./fields";
import { useLanguage } from "./providers";
import { Loaded } from "./states";
import { Button } from "./ui";

/** Creates a tour, or edits `tour`. Once somebody booked, the server refuses to move the dates. */
export default function TourForm({ tour, onSaved, backTo }: { tour?: any; onSaved?: (...args: any[]) => any; backTo?: any }) {
  const { t } = useLanguage();
  const sites = useApi("/sites");
  const [siteIds, setSiteIds] = useState(tour?.sites.map((site) => site.id) || []);
  const [photos, setPhotos] = useState(tour?.photos.map((photo) => photo.url) || []);
  const [starts, setStarts] = useState(tour ? toDateTimeInput(tour.starts_at) : "");
  const [ends, setEnds] = useState(tour ? toDateTimeInput(tour.ends_at) : "");
  const [soonest] = useState(() => toDateTimeInput(Date.now()));
  const seats = tour?.participants.length || 0;

  const send = async (fields) => {
    const body = {
      ...fields,
      starts_at: seats ? tour.starts_at : new Date(starts).toISOString(),
      ends_at: seats ? tour.ends_at : new Date(ends).toISOString(),
      site_ids: siteIds,
      photo_urls: photos,
    };
    onSaved?.(tour ? await put(`/tours/${tour.id}`, body) : await post("/tours", body));
  };

  return (
    <Form
      submitLabel={tour ? t("Save changes", "حفظ التغييرات") : t("Create tour", "إنشاء الجولة")}
      onSend={send}
      extra={
        <Button kind="outline" href={backTo}>
          {t("Go back", "رجوع")}
        </Button>
      }
    >
      <BilingualField label={t("Title", "العنوان")} name="title" value={tour?.title} required maxLength={120} />
      <BilingualField label={t("Description", "الوصف")} name="description" value={tour?.description} required rows={4} maxLength={4000} />
      <Loaded from={sites}>
        {(list) => (
          <PickMany
            label={t("Sites", "المواقع")}
            hint={t("Choose at least one, up to ten.", "اختر موقعًا واحدًا على الأقل وعشرة على الأكثر.")}
            options={list}
            value={siteIds}
            onChange={setSiteIds}
            max={10}
            needed={t("Choose at least one site.", "اختر موقعًا واحدًا على الأقل.")}
          />
        )}
      </Loaded>
      <div className="grid gap-4 sm:grid-cols-2">
        <Field
          type="datetime-local"
          label={t("Start", "البداية")}
          required
          disabled={seats > 0}
          min={tour ? undefined : soonest}
          value={starts}
          onChange={(event) => setStarts(event.target.value)}
        />
        <Field
          type="datetime-local"
          label={t("End", "النهاية")}
          required
          disabled={seats > 0}
          min={starts || undefined}
          value={ends}
          onChange={(event) => setEnds(event.target.value)}
        />
        {seats > 0 && (
          <p className="text-sm text-soft sm:col-span-2">
            {t("The dates cannot change because visitors have already booked.", "لا يمكن تغيير الموعد لأن زوارًا حجزوا بالفعل.")}
          </p>
        )}
        <Field
          type="number"
          label={t("Seats", "عدد المقاعد")}
          name="capacity"
          required
          min={Math.max(1, seats)}
          max={500}
          defaultValue={tour?.capacity}
          hint={seats ? t(`${seats} already booked`, `المحجوز حتى الآن: ${seats}`) : undefined}
        />
        <Field
          type="number"
          label={t("Price per person (₪)", "السعر للشخص (₪)")}
          name="price_per_person"
          required
          min={0}
          max={100000}
          defaultValue={tour?.price_per_person}
        />
      </div>
      <PhotosField label={t("Photos, optional", "الصور، اختيارية")} value={photos} onChange={setPhotos} artId={tour?.id} />
    </Form>
  );
}
