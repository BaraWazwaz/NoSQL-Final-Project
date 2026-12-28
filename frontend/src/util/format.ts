// Dates, money and names as people read them.

// Arabic text with the digits 0-9, like the prices and phone numbers.
const LOCALES = { en: "en-GB", ar: "ar-EG-u-nu-latn" };
const DAY_MS = 86400000;

const format = (value, language, options) => new Intl.DateTimeFormat(LOCALES[language], options).format(new Date(value));

export const formatDate = (value, language) =>
  format(value, language, { weekday: "short", day: "numeric", month: "short", year: "numeric" });

export const formatTime = (value, language) => format(value, language, { hour: "2-digit", minute: "2-digit", hour12: false });

/** "11:00:42" */
export const formatClock = (value, language) => format(value, language, { hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: false });

/** "Fri, 22 Jan 2027, 11:00" */
export const formatDateTime = (value, language) =>
  `${formatDate(value, language)}${language === "ar" ? "،" : ","} ${formatTime(value, language)}`;

/** Nights of a stay are calendar dates kept in UTC, so they must not move with the visitor's time zone. */
export const formatNight = (value, language) =>
  format(value, language, { weekday: "short", day: "numeric", month: "short", year: "numeric", timeZone: "UTC" });

export const formatMonth = (value, language) => format(value, language, { month: "short", year: "numeric", timeZone: "UTC" });

export const monthName = (number, language) => format(Date.UTC(2024, number - 1, 15), language, { month: "short", timeZone: "UTC" });

/** 0 is Monday, as the API counts. 1 January 2024 was a Monday. */
export const weekdayName = (number, language) => format(Date.UTC(2024, 0, 1 + number), language, { weekday: "short", timeZone: "UTC" });

/** "17 Jan", a day of the charts. */
export const formatDay = (value, language) => format(value, language, { day: "numeric", month: "short", timeZone: "UTC" });

const PLURALS = new Intl.PluralRules("ar");

/** Arabic counts five ways: countArabic(5, ["تقييم واحد", "تقييمان", "تقييمات", "تقييمًا", "تقييم"]) is "5 تقييمات". */
export function countArabic(count, [one, two, few, many, other]) {
  const form = PLURALS.select(count);
  if (form === "one") return one;
  if (form === "two") return two;
  return `${count} ${{ few, many }[form] || other}`;
}

/** Puts a tour's date after its title. */
export const withDate = (title, date, language) => `${title}${language === "ar" ? "،" : ","} ${formatDate(date, language)}`;

export const formatNumber = (value, language) => new Intl.NumberFormat(LOCALES[language]).format(value);

/** "2027-01-22" of a date in the visitor's own time zone, for date boxes. */
export function toDateInput(value) {
  const date = new Date(value);
  return new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
}

/** "2027-01-22T11:00" in the visitor's own time zone, for date and time boxes. */
export function toDateTimeInput(value) {
  const date = new Date(value);
  return new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16);
}

export const nightsBetween = (arrival, departure) => Math.round((Date.parse(departure) - Date.parse(arrival)) / DAY_MS) || 0;

/** The moment a chosen day starts or ends here, for the API. Empty while the date is unfinished. */
export function dayEdge(date, end = false) {
  const moment = new Date(`${date}T${end ? "23:59:59" : "00:00:00"}`);
  return Number.isNaN(moment.getTime()) ? "" : moment.toISOString();
}

/** True when every night from arrival up to the day before departure lies in one of the room's free ranges. */
export function isFree(room, arrival, departure) {
  const first = Date.parse(arrival);
  const last = Date.parse(departure) - DAY_MS;
  return last >= first && room.available_dates.some(({ start, end }) => Date.parse(start) <= first && last <= Date.parse(end));
}

/** Cities are stored in both languages at once: "بيت لحم / Bethlehem". */
export function cityName(city, language) {
  const parts = city.split("/").map((part) => part.trim());
  return parts.find((part) => /[\u0600-\u06ff]/.test(part) === (language === "ar")) || parts[0];
}

export const directionsUrl = ({ lat, lng }) => `https://www.google.com/maps/dir/?api=1&destination=${lat},${lng}`;

/** The refund the server will give: all of it when cancelled in time (the staff always refund everything), or null. */
export function refundFor(booking, byStaff = false) {
  const inTime = Date.parse(booking.window_start) - Date.now() >= 48 * 3600000;
  return byStaff || inTime ? booking.total_invoice_ils : null;
}
