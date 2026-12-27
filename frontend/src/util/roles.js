// What each role sees in its menu, where it lands, and which pages it may open.
// Labels are [English, Arabic].

export const ROLE_NAMES = {
  VISITOR: ["Visitor", "زائر"],
  GUIDE: ["Guide", "مرشد"],
  DESK: ["Desk", "مكتب الاستقبال"],
  ANALYST: ["Analyst", "محلل"],
  ADMIN: ["Admin", "مدير"],
};

const sites = { href: "/sites", icon: "pin", label: ["Sites", "المواقع"] };
const guesthouses = { href: "/guesthouses", icon: "bed", label: ["Guesthouses", "بيوت الضيافة"] };
const tours = { href: "/tours", icon: "flag", label: ["Tours", "الجولات"] };
const guides = { href: "/guides", icon: "people", label: ["Guides", "المرشدون"] };
const desk = [
  { href: "/desk/bookings", icon: "ticket", label: ["Bookings", "الحجوزات"] },
  { href: "/desk/tours", icon: "flag", label: ["Tours", "الجولات"] },
  { href: "/desk/reviews", icon: "star", label: ["Reviews", "التقييمات"] },
  { href: "/desk/accounts", icon: "people", label: ["Accounts", "الحسابات"] },
];
const dashboard = { href: "/analytics", icon: "chart", label: ["Dashboard", "لوحة التحليلات"] };

export const MENUS = {
  VISITOR: [
    { href: "/", icon: "home", label: ["Home", "الرئيسية"] },
    sites,
    guesthouses,
    tours,
    { ...guides, phone: false },
    { href: "/bookings", icon: "ticket", label: ["My bookings", "حجوزاتي"], short: ["Bookings", "حجوزاتي"] },
  ],
  GUIDE: [{ href: "/guide/tours", icon: "ticket", label: ["My tours", "جولاتي"] }, sites, guesthouses, tours, guides],
  DESK: desk,
  ANALYST: [dashboard, { href: "/analytics/reviews", icon: "star", label: ["Reviews", "التقييمات"] }, sites, guesthouses, tours],
  ADMIN: [
    dashboard,
    ...desk,
    { href: "/admin/sites", icon: "pin", label: ["Manage sites", "إدارة المواقع"] },
    { href: "/admin/guesthouses", icon: "bed", label: ["Manage guesthouses", "إدارة بيوت الضيافة"] },
    { href: "/admin/health", icon: "pulse", label: ["System health", "حالة النظام"] },
  ],
};

export const homeOf = (role) => MENUS[role][0].href;
export const hasSidebar = (role) => role === "DESK" || role === "ANALYST" || role === "ADMIN";

const RULES = [
  ["/bookings", ["VISITOR"]],
  ["/guide/", ["GUIDE"]],
  ["/desk/", ["DESK", "ADMIN"]],
  ["/analytics", ["ANALYST", "ADMIN"]],
  ["/admin/", ["ADMIN"]],
];

export function mayOpen(role, path) {
  const rule = RULES.find(([start]) => path.startsWith(start));
  return !rule || rule[1].includes(role);
}

/** The menu entry of the page that is open (the longest address that fits). */
export function activeItem(menu, path) {
  return menu
    .filter(({ href }) => path === href || (href !== "/" && path.startsWith(`${href}/`)))
    .sort((a, b) => b.href.length - a.href.length)[0];
}
