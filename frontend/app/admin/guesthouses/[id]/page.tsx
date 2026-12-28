"use client";

import { useState } from "react";
import { useParams } from "next/navigation";
import ConfirmButton from "@/components/confirm";
import DeletePlace from "@/components/delete-place";
import { BilingualField, Field, Form, PhotosField } from "@/components/fields";
import fresh from "@/components/fresh";
import LoadPage from "@/components/load-page";
import PlaceForm from "@/components/place-form";
import { useLanguage } from "@/components/providers";
import { Button, Page, Price, Section, TextLink } from "@/components/ui";
import { post, put, remove } from "@/util/api";
import { countArabic, formatNight } from "@/util/format";
import { useApi } from "@/util/hooks";

function EditGuesthousePage() {
  const { id } = useParams();
  const house = useApi(`/guesthouses/${id}`);
  return <LoadPage from={house}>{(data) => <EditGuesthouse house={data} reload={house.reload} />}</LoadPage>;
}

function EditGuesthouse({ house, reload }: { house?: any; reload?: any }) {
  const { t, pick } = useLanguage();
  const list = "/admin/guesthouses";
  return (
    <Page
      title={pick(house.name)}
      note={<TextLink href={`/guesthouses/${house.id}`}>{t("See the public page", "عرض صفحة بيت الضيافة")}</TextLink>}
    >
      <div className="flex max-w-3xl flex-col gap-14">
        <Rooms house={house} reload={reload} />
        <Contacts house={house} reload={reload} />
        <Section title={t("Details", "التفاصيل")}>
          <PlaceForm
            api="/guesthouses"
            place={house}
            backTo={list}
            onSaved={reload}
            showSaved
          />
        </Section>
      </div>
      <DeletePlace api="/guesthouses" place={house} backTo={list} label={t("Delete guesthouse", "حذف بيت الضيافة")}>
        {t("Its rooms and contacts are deleted too.", "تُحذف غرفه ووسائل التواصل أيضًا.")}
      </DeletePlace>
    </Page>
  );
}

function Rooms({ house, reload }: { house?: any; reload?: any }) {
  const { t, pick, language } = useLanguage();
  const [editing, setEditing] = useState<string | null>(null); // a room id, or "new"
  const done = () => {
    setEditing(null);
    reload();
  };
  return (
    <Section title={t("Rooms", "الغرف")}>
      <ul className="divide-y divide-line border-y border-line">
        {house.rooms.map((room) => (
          <li key={room.id} className="py-4">
            {editing === room.id ? (
              <RoomForm house={house} room={room} onDone={done} onClose={() => setEditing(null)} />
            ) : (
              <div className="flex flex-wrap items-center gap-x-5 gap-y-3">
                <div className="min-w-48 flex-1">
                  <p className="font-semibold">{pick(room.name)}</p>
                  <p className="text-soft">
                    {t(`Sleeps ${room.persons_per_room},`, `تتسع ل${countArabic(room.persons_per_room, ["شخص واحد", "شخصين", "أشخاص", "شخصًا", "شخص"])}،`)} <Price amount={room.price_per_night} />{" "}
                    {t("per night", "لليلة")}
                  </p>
                  <p className="text-sm text-soft">
                    {room.available_dates.length
                      ? room.available_dates.map(({ start, end }) => (
                          <span key={start} className="block">
                            {t(`Available ${formatNight(start, language)} to ${formatNight(end, language)}`, `متاحة من ${formatNight(start, language)} إلى ${formatNight(end, language)}`)}
                          </span>
                        ))
                      : t("No nights available", "لا توجد ليالٍ متاحة")}
                  </p>
                </div>
                <div className="flex gap-3">
                  <Button kind="outline" aria-label={t(`Edit ${pick(room.name)}`, `تعديل ${pick(room.name)}`)} onClick={() => setEditing(room.id)}>
                    {t("Edit", "تعديل")}
                  </Button>
                  <ConfirmButton
                    label={t("Delete", "حذف")}
                    aria-label={t(`Delete ${pick(room.name)}`, `حذف ${pick(room.name)}`)}
                    title={t(`Delete ${pick(room.name)}?`, `حذف ${pick(room.name)}؟`)}
                    confirmLabel={t("Delete room", "حذف الغرفة")}
                    onConfirm={async () => {
                      await remove(`/guesthouses/${house.id}/rooms/${room.id}`);
                      reload();
                    }}
                  >
                    {t("A room with active bookings cannot be deleted.", "لا يمكن حذف غرفة عليها حجوزات قائمة.")}
                  </ConfirmButton>
                </div>
              </div>
            )}
          </li>
        ))}
      </ul>
      <div className="mt-5">
        {editing === "new" ? (
          <RoomForm house={house} onDone={done} onClose={() => setEditing(null)} />
        ) : (
          <Button kind="outline" onClick={() => setEditing("new")}>
            {t("Add a room", "إضافة غرفة")}
          </Button>
        )}
      </div>
    </Section>
  );
}

function RoomForm({ house, room, onDone, onClose }: { house?: any; room?: any; onDone?: (...args: any[]) => any; onClose?: (...args: any[]) => any }) {
  const { t } = useLanguage();
  const [photos, setPhotos] = useState(room?.photos.map(({ url }) => url) || []);
  const [from, setFrom] = useState(room?.available_dates[0]?.start.slice(0, 10) || "");
  const base = `/guesthouses/${house.id}/rooms`;
  return (
    <Form
      focusFirst
      submitLabel={room ? t("Save room", "حفظ الغرفة") : t("Add room", "إضافة الغرفة")}
      onSend={async (fields) => {
        const body = { ...fields, photo_urls: photos };
        await (room ? put(`${base}/${room.id}`, body) : post(base, body));
        onDone?.();
      }}
      extra={
        <Button kind="outline" data-leave onClick={onClose}>
          {t("Go back", "رجوع")}
        </Button>
      }
    >
      <BilingualField label={t("Room name", "اسم الغرفة")} name="name" value={room?.name} required maxLength={120} />
      <BilingualField label={t("Description", "الوصف")} name="description" value={room?.description} required rows={2} maxLength={2000} />
      <div className="grid gap-4 sm:grid-cols-2">
        <Field label={t("People", "عدد الأشخاص")} name="persons_per_room" type="number" min={1} max={20} required defaultValue={room?.persons_per_room} />
        <Field label={t("Price per night (₪)", "السعر لليلة (₪)")} name="price_per_night" type="number" min={0} max={100000} required defaultValue={room?.price_per_night} />
        <Field label={t("First available night", "أول ليلة متاحة")} name="available_from" type="date" required value={from} onChange={(event) => setFrom(event.target.value)} />
        <Field
          label={t("Last available night", "آخر ليلة متاحة")}
          name="available_to"
          type="date"
          required
          min={from || undefined}
          defaultValue={room?.available_dates.at(-1)?.end.slice(0, 10)}
        />
      </div>
      {room && <p className="text-sm text-soft">{t("Nights that are already booked stay taken.", "تبقى الليالي المحجوزة محجوزة.")}</p>}
      <PhotosField label={t("Photos, optional", "الصور، اختيارية")} value={photos} onChange={setPhotos} artId="room" />
    </Form>
  );
}

function Contacts({ house, reload }: { house?: any; reload?: any }) {
  const { t, pick } = useLanguage();
  const [adding, setAdding] = useState(false);
  const [method, setMethod] = useState("PHONE");
  const methods = {
    PHONE: t("Phone", "هاتف"),
    WHATSAPP: t("WhatsApp", "واتساب"),
    EMAIL: t("Email", "بريد إلكتروني"),
    FACEBOOK: t("Facebook", "فيسبوك"),
    INSTAGRAM: t("Instagram", "إنستغرام"),
    WEBSITE: t("Website", "موقع إلكتروني"),
  };
  const isPhone = method === "PHONE" || method === "WHATSAPP";
  return (
    <Section title={t("Contacts", "وسائل التواصل")}>
      <ul className="divide-y divide-line border-y border-line">
        {house.contacts.map((contact, i) => (
          <li key={i} className="flex flex-wrap items-center justify-between gap-3 py-3">
            <span className="min-w-0">
              <span className="block font-semibold">{pick(contact.line_name)}</span>
              <span className="text-soft wrap-anywhere">
                {methods[contact.contact_method]}: <bdi dir="ltr">{contact.contact_address}</bdi>
              </span>
            </span>
            <ConfirmButton
              label={t("Remove", "إزالة")}
              aria-label={t(`Remove ${pick(contact.line_name)}`, `إزالة ${pick(contact.line_name)}`)}
              title={t("Remove this contact?", "إزالة وسيلة التواصل هذه؟")}
              confirmLabel={t("Remove", "إزالة")}
              onConfirm={async () => {
                await remove(`/guesthouses/${house.id}/contacts/${i}`);
                reload();
              }}
            >
              <bdi dir="ltr">{contact.contact_address}</bdi>
            </ConfirmButton>
          </li>
        ))}
      </ul>
      <div className="mt-5">
        {adding ? (
          <Form
            focusFirst
            submitLabel={t("Add contact", "إضافة وسيلة التواصل")}
            onSend={async (fields) => {
              await post(`/guesthouses/${house.id}/contacts`, fields);
              setAdding(false);
              reload();
            }}
            extra={
              <Button kind="outline" data-leave onClick={() => setAdding(false)}>
                {t("Go back", "رجوع")}
              </Button>
            }
          >
            <BilingualField label={t("Name", "الاسم")} name="line_name" required maxLength={80} />
            <div className="grid gap-4 sm:grid-cols-2">
              <Field
                label={t("Type", "النوع")}
                name="contact_method"
                value={method}
                onChange={(event) => setMethod(event.target.value)}
                options={Object.entries(methods).map(([value, label]) => ({ value, label }))}
              />
              <Field
                label={isPhone ? t("Number", "الرقم") : method === "EMAIL" ? t("Email", "البريد الإلكتروني") : t("Link", "الرابط")}
                name="contact_address"
                type={isPhone ? "tel" : method === "EMAIL" ? "email" : "url"}
                placeholder={isPhone ? "+970 2 274 0000" : method === "EMAIL" ? "stay@example.com" : "https://"}
                required
                minLength={3}
                maxLength={200}
                dir="ltr"
              />
            </div>
          </Form>
        ) : (
          <Button kind="outline" onClick={() => setAdding(true)}>
            {t("Add a contact", "إضافة وسيلة تواصل")}
          </Button>
        )}
      </div>
    </Section>
  );
}

export default fresh(EditGuesthousePage);
