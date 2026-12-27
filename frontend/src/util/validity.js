// The browser checks the forms, but it explains mistakes in its own language. These are the same messages in the language of the site.

import { formatDateTime, formatNight, formatNumber } from "./format";

const told = new WeakSet(); // boxes that carry a message from here

function messageFor(box, t, language) {
  const { validity, type, min, max, minLength, title } = box;
  const limit = (value) =>
    type === "date" ? formatNight(value, language) : type === "datetime-local" ? formatDateTime(value, language) : formatNumber(value, language);
  if (validity.badInput) return t("This is not complete. Check it and try again.", "القيمة غير مكتملة. راجعها ثم حاول مرة أخرى.");
  if (validity.valueMissing) return type === "radio" ? t("Choose one.", "اختر واحدًا.") : t("Fill in this field.", "املأ هذا الحقل.");
  if (validity.typeMismatch) {
    return type === "email"
      ? t("Write a full email address, like name@example.com.", "اكتب البريد الإلكتروني كاملًا، مثل name@example.com.")
      : t("Write a full address that starts with https://", "اكتب الرابط كاملًا بدءًا من https://");
  }
  if (validity.patternMismatch) return title;
  if (validity.tooShort) return t(`Write at least ${minLength} characters.`, `اكتب ${minLength} أحرف على الأقل.`);
  if (validity.rangeUnderflow) return t(`The lowest allowed is ${limit(min)}.`, `أقل قيمة مسموحة: ${limit(min)}.`);
  if (validity.rangeOverflow) return t(`The highest allowed is ${limit(max)}.`, `أعلى قيمة مسموحة: ${limit(max)}.`);
  if (validity.stepMismatch) return t("Write a whole number.", "اكتب عددًا صحيحًا.");
  return "";
}

export function explain(box, t, language) {
  if (box.validity.customError) return; // it already says something of its own
  const message = messageFor(box, t, language);
  if (!message) return;
  box.setCustomValidity(message);
  told.add(box);
}

/** A box with a message counts as wrong until the message is taken away, so this runs before every new check. */
export function forget(boxes) {
  for (const box of boxes) {
    if (told.delete(box)) box.setCustomValidity("");
  }
}
