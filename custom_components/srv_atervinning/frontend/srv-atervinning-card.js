/**
 * SRV atervinning: dashboard cards for Home Assistant.
 * Bundled with the SRV atervinning integration, which loads this file.
 *
 * srv-atervinning-card      Everything at one address: a reminder the day
 *                           before, a tile per container, the coming dates
 *                           and a month calendar.
 * srv-atervinning-bin-card  One container, for a sections dashboard.
 */

const CARD_VERSION = "2.1.1";

// While it starts, the Home Assistant frontend replaces window.customElements
// and HTMLElement with a polyfill for scoped registries. This file often runs
// before that, and what is registered then is forgotten: the dashboard shows
// "Configuration error". So wait for the app, before any class or define call.
await customElements.whenDefined("home-assistant");

const DOMAIN = "srv_atervinning";
const IMAGES = `/${DOMAIN}/images`;

// Texts of the cards. Letters outside ASCII are written as \u escapes, so the
// file reads the same in any encoding.
const CARD_STRINGS = {
  en: {
    today: "Today",
    tomorrow: "Tomorrow",
    inProgress: "Now",
    noDate: "No date yet",
    unavailable: "Unavailable",
    todayTitle: "Today: {names}",
    tomorrowTitle: "Tomorrow: {names}",
    soonTitle: "{when}: {names}",
    windowTitle: "This week: {names}",
    binsBy6: "Put the bins out tonight: they should be at the pickup point by 06:00.",
    binsToday: "Put the bins out now: they should be at the pickup point by 06:00.",
    lidBy6: "Make sure the lid is free and easy to reach from 06:00 on the first day.",
    metalBox: "Hang the metal box on the glass bin.",
    windowText: "Emptied on any day up to and including {date}.",
    until: "until {date}",
    week: "week {week}",
    upcoming: "Coming up",
    calendar: "Calendar",
    previousMonth: "Previous month",
    nextMonth: "Next month",
    nothingThatDay: "Nothing is collected on this day.",
    delivery: "New bin delivered",
    takeback: "Old bin collected",
    extra: "Extra emptying",
    other: "Other job",
    noDevice:
      "No address from SRV \u00e5tervinning was found. Add the integration under Settings \u2192 Devices & services first.",
    noEntity: "Choose a container in the settings of the card.",
    address: "Address",
    noAddresses: "No addresses found",
    title: "Title (empty for the address)",
    showHeader: "Show the address at the top",
    layout: "Containers",
    tiles: "Tiles",
    list: "List",
    hidden: "Hidden",
    showBanner: "Show reminders",
    showCalendar: "Show a month calendar",
    upcomingCount: "Dates in the list (0 hides it)",
    containers: "Containers to show",
    container: "Container",
    name: "Name (empty for the name of the entity)",
    overviewName: "SRV \u00e5tervinning",
    overviewDescription:
      "When SRV \u00e5tervinning empties the bins and tanks at your address, with a reminder the day before.",
    binName: "SRV \u00e5tervinning container",
    binDescription: "When SRV \u00e5tervinning next empties one bin or tank.",
  },
  sv: {
    today: "Idag",
    tomorrow: "Imorgon",
    inProgress: "P\u00e5g\u00e5r",
    noDate: "Inget datum \u00e4n",
    unavailable: "Ej tillg\u00e4nglig",
    todayTitle: "Idag: {names}",
    tomorrowTitle: "Imorgon: {names}",
    soonTitle: "{when}: {names}",
    windowTitle: "Den h\u00e4r veckan: {names}",
    binsBy6: "St\u00e4ll ut k\u00e4rlen ikv\u00e4ll: de ska st\u00e5 vid h\u00e4mtst\u00e4llet senast kl. 06.00.",
    binsToday: "St\u00e4ll ut k\u00e4rlen nu: de ska st\u00e5 vid h\u00e4mtst\u00e4llet senast kl. 06.00.",
    lidBy6:
      "Se till att locket \u00e4r fritt och l\u00e4tt att komma \u00e5t fr\u00e5n kl. 06.00 f\u00f6rsta dagen.",
    metalBox: "H\u00e4ng metallbeh\u00e5llaren p\u00e5 glask\u00e4rlet.",
    windowText: "T\u00f6ms n\u00e5gon dag till och med {date}.",
    until: "t.o.m. {date}",
    week: "v. {week}",
    upcoming: "Kommande h\u00e4mtningar",
    calendar: "Kalender",
    previousMonth: "F\u00f6reg\u00e5ende m\u00e5nad",
    nextMonth: "N\u00e4sta m\u00e5nad",
    nothingThatDay: "Inget h\u00e4mtas den h\u00e4r dagen.",
    delivery: "Nytt k\u00e4rl levereras",
    takeback: "Gammalt k\u00e4rl h\u00e4mtas",
    extra: "Extra t\u00f6mning",
    other: "Annat uppdrag",
    noDevice:
      "Hittade ingen adress fr\u00e5n SRV \u00e5tervinning. L\u00e4gg f\u00f6rst till integrationen under Inst\u00e4llningar \u2192 Enheter och tj\u00e4nster.",
    noEntity: "V\u00e4lj ett k\u00e4rl i kortets inst\u00e4llningar.",
    address: "Adress",
    noAddresses: "Hittade inga adresser",
    title: "Rubrik (tom f\u00f6r adressen)",
    showHeader: "Visa adressen \u00f6verst",
    layout: "K\u00e4rl",
    tiles: "Rutor",
    list: "Lista",
    hidden: "Dolda",
    showBanner: "Visa p\u00e5minnelser",
    showCalendar: "Visa en m\u00e5nadskalender",
    upcomingCount: "Datum i listan (0 d\u00f6ljer den)",
    containers: "K\u00e4rl att visa",
    container: "K\u00e4rl",
    name: "Namn (tomt f\u00f6r entitetens namn)",
    overviewName: "SRV \u00e5tervinning",
    overviewDescription:
      "N\u00e4r SRV \u00e5tervinning t\u00f6mmer k\u00e4rl och brunnar p\u00e5 din adress, med en p\u00e5minnelse dagen innan.",
    binName: "SRV \u00e5tervinning, k\u00e4rl",
    binDescription: "N\u00e4r SRV \u00e5tervinning t\u00f6mmer ett k\u00e4rl eller en brunn n\u00e4sta g\u00e5ng.",
  },
};

// The colour of each kind of waste: the colours of the national sorting
// signs, and of sludge and grease on the site of SRV, made light enough to
// show on dark themes too.
const WASTE_COLORS = {
  food_waste: "#00a04b",
  residual_waste: "#6d7b84",
  food_and_residual_waste: "#00a04b",
  paper_and_plastic_packaging: "#bea064",
  glass_and_metal_packaging: "#1daf8e",
  glass_packaging: "#1daf8e",
  metal_packaging: "#6a8a9a",
  garden_waste: "#2e8b57",
  four_compartment_bin_1: "#009b34",
  four_compartment_bin_2: "#009b34",
  sludge: "#4974a5",
  grease: "#ea5166",
  latrine: "#a07a4f",
  other: "#7d8b92",
};

// Tanks are emptied with a hose: the lid has to be free. Everything else is
// a bin, or a sack, that is put out by the road.
const TANKS = new Set(["sludge", "grease"]);

// The box for metal packaging of Sortera hemma hangs on the glass bin, but
// only on the day it is emptied.
const METAL = new Set(["glass_and_metal_packaging", "metal_packaging"]);

const DAY_MS = 86400000;

function cardLanguage(code) {
  const base = String(code || "").toLowerCase().split(/[-_]/)[0];
  return CARD_STRINGS[base] ? base : "en";
}

const hassLanguage = (hass) =>
  cardLanguage(hass && ((hass.locale && hass.locale.language) || hass.language));

// Dates and numbers follow the language of the user, like the rest of Home Assistant.
const hassLocale = (hass) =>
  (hass && ((hass.locale && hass.locale.language) || hass.language)) || "en";

const HTML_ESCAPES = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
const escapeHtml = (text) => String(text).replace(/[&<>"']/g, (char) => HTML_ESCAPES[char]);

const format = (text, values) =>
  text.replace(/\{(\w+)\}/g, (match, key) => (key in values ? values[key] : match));

const capitalize = (text) => (text ? text[0].toLocaleUpperCase() + text.slice(1) : text);

// --- Dates -----------------------------------------------------------------
// Pickups are whole days. They are kept as "YYYY-MM-DD" strings and turned
// into midnight UTC to count and format, so no time zone can move them.

const ISO_DATE = /^\d{4}-\d{2}-\d{2}$/;
const isDate = (value) => typeof value === "string" && ISO_DATE.test(value);

function utc(date) {
  const [year, month, day] = date.split("-").map(Number);
  return new Date(Date.UTC(year, month - 1, day));
}

const isoOf = (date) => date.toISOString().slice(0, 10);
const addDays = (date, days) => isoOf(new Date(utc(date).getTime() + days * DAY_MS));
const daysBetween = (from, to) => Math.round((utc(to) - utc(from)) / DAY_MS);

// The time zone of the dates: the one of the server, unless the user chose
// to see times in the time zone of the browser.
function timeZoneOf(hass) {
  if (hass && hass.locale && hass.locale.time_zone === "local") return undefined;
  return (hass && hass.config && hass.config.time_zone) || undefined;
}

// Today, as "YYYY-MM-DD", and the hour, where the dates are.
function clock(hass) {
  const now = new Date();
  const timeZone = timeZoneOf(hass);
  const parts = {};
  for (const part of new Intl.DateTimeFormat("en-US", {
    timeZone,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    hourCycle: "h23",
  }).formatToParts(now)) {
    parts[part.type] = part.value;
  }
  return { today: `${parts.year}-${parts.month}-${parts.day}`, hour: Number(parts.hour) };
}

function formatDate(date, locale, options) {
  return new Intl.DateTimeFormat(locale, { timeZone: "UTC", ...options }).format(utc(date));
}

// "tis 8 dec.", or "tis 8 dec. 2027" when the date is in another year.
function shortDate(date, today, locale) {
  const options = { weekday: "short", day: "numeric", month: "short" };
  if (date.slice(0, 4) !== today.slice(0, 4)) options.year = "numeric";
  return formatDate(date, locale, options);
}

// "16-22 aug." for a window of days.
function rangeDate(start, end, today, locale) {
  const options = { day: "numeric", month: "short" };
  if (end.slice(0, 4) !== today.slice(0, 4)) options.year = "numeric";
  const formatter = new Intl.DateTimeFormat(locale, { timeZone: "UTC", ...options });
  return formatter.formatRange ? formatter.formatRange(utc(start), utc(end)) : `${formatter.format(utc(start))} \u2013 ${formatter.format(utc(end))}`;
}

// "Today", "Tomorrow", "In 5 days", "In 3 weeks", "In 8 months".
function countdown(days, strings, locale) {
  if (days <= 0) return strings.today;
  if (days === 1) return strings.tomorrow;
  const relative = new Intl.RelativeTimeFormat(locale, { numeric: "auto" });
  if (days < 14) return capitalize(relative.format(days, "day"));
  if (days < 60) return capitalize(relative.format(Math.round(days / 7), "week"));
  return capitalize(relative.format(Math.round(days / 30.44), "month"));
}

const weekNumber = (weeks) => {
  const match = /(\d+)/.exec(weeks || "");
  return match ? match[1] : "";
};

// --- Entities ----------------------------------------------------------------

const isSrvDevice = (device) =>
  Boolean(
    device &&
      ((device.identifiers &&
        device.identifiers.some((pair) => Array.isArray(pair) && pair[0] === DOMAIN)) ||
        (device.manufacturer && device.manufacturer.toLowerCase().startsWith("srv")))
  );

const srvDevices = (hass) => Object.values((hass && hass.devices) || {}).filter(isSrvDevice);

function deviceName(device) {
  return (device && (device.name_by_user || device.name)) || "";
}

// The name of a container without the address in front, and the container
// in brackets after it: "Sludge emptying (Tank 5 kbm)" is the sludge of the tank.
function containerName(state, device) {
  const attributes = state.attributes || {};
  let name = attributes.friendly_name || state.entity_id;
  const prefix = deviceName(device);
  if (prefix && name.startsWith(`${prefix} `)) name = name.slice(prefix.length + 1);
  const type = attributes.container_type;
  if (type && name.endsWith(` (${type})`)) name = name.slice(0, -type.length - 3);
  return capitalize(name);
}

const isContainer = (state) =>
  Boolean(state && state.attributes && state.attributes.container_id !== undefined);

// The sensors of the containers at an address.
function containerStates(hass, device) {
  if (!hass || !device) return [];
  const registry = hass.entities || {};
  const found = [];
  for (const [entityId, entry] of Object.entries(registry)) {
    if (entry.device_id !== device.id || !entityId.startsWith("sensor.")) continue;
    if (entry.platform && entry.platform !== DOMAIN) continue;
    const state = hass.states[entityId];
    if (isContainer(state)) found.push(state);
  }
  return found;
}

// How many days before a pickup to remind: the option of the integration,
// which the binary sensor "Pickup soon" of the address tells.
function advanceDays(hass, device) {
  for (const [entityId, entry] of Object.entries((hass && hass.entities) || {})) {
    if (!device || entry.device_id !== device.id || entry.translation_key !== "pickup_soon") continue;
    const state = hass.states[entityId];
    const days = state && state.attributes && state.attributes.advance_days;
    if (Number.isInteger(days)) return days;
  }
  return 1;
}

// Everything the card shows about a container. The next emptying comes from
// the list of pickups when there is one, so the card is right at midnight too.
function containerView(state, device, today) {
  const attributes = state.attributes || {};
  const waste = attributes.waste || "other";
  const known = isDate(state.state);
  const pickups = (Array.isArray(attributes.pickups) ? attributes.pickups : [])
    .filter((pickup) => pickup && isDate(pickup.date) && (pickup.last_day || pickup.date) >= today)
    .sort((a, b) => (a.date < b.date ? -1 : a.date > b.date ? 1 : 0));
  const next = pickups.find((pickup) => !pickup.kind || pickup.kind === "emptying");
  const fromState = known && (attributes.last_day || state.state) >= today;
  let date = null;
  let lastDay = null;
  let weeks = "";
  if (next) {
    date = next.date;
    lastDay = isDate(next.last_day) ? next.last_day : null;
    weeks = next.weeks || "";
  } else if (fromState) {
    date = state.state;
    lastDay = isDate(attributes.last_day) ? attributes.last_day : null;
    weeks = attributes.weeks || "";
  }
  return {
    entityId: state.entity_id,
    name: containerName(state, device),
    type: attributes.container_type || "",
    waste,
    color: WASTE_COLORS[waste] || WASTE_COLORS.other,
    picture: attributes.picture,
    tank: TANKS.has(waste),
    available: state.state !== "unavailable",
    date,
    lastDay,
    weeks,
    pickups,
  };
}

const pictureUrl = (picture) =>
  picture ? `${IMAGES}/${encodeURIComponent(picture)}.svg?v=${CARD_VERSION}` : "";

function pictureHtml(view, size) {
  const url = pictureUrl(view.picture);
  return `<span class="pic" style="--size:${size}px">${
    url ? `<img src="${escapeHtml(url)}" alt="" loading="lazy">` : ""
  }</span>`;
}

// The countdown of the next emptying: "Tomorrow", or "Now" in a window.
function nextPill(view, today, strings, locale) {
  if (!view.available) return { text: strings.unavailable, tone: "off" };
  if (!view.date) return { text: strings.noDate, tone: "off" };
  if (view.date < today) return { text: strings.inProgress, tone: "now" };
  const days = daysBetween(today, view.date);
  return { text: countdown(days, strings, locale), tone: days <= 1 ? "now" : "" };
}

function nextDateText(view, today, strings, locale) {
  if (!view.date) return "";
  if (view.lastDay) {
    const range = rangeDate(view.date, view.lastDay, today, locale);
    const week = weekNumber(view.weeks);
    return week ? `${range} \u00b7 ${format(strings.week, { week })}` : range;
  }
  return capitalize(shortDate(view.date, today, locale));
}

function jobText(pickup, strings) {
  if (pickup.extra) return strings.extra;
  if (pickup.kind && pickup.kind !== "emptying") return strings[pickup.kind] || strings.other;
  return "";
}

// The reminders above the containers: today, tomorrow, the days after that when
// the user wants to know earlier, and windows that have begun.
function banners(views, today, hour, advance, strings, locale) {
  const list = new Intl.ListFormat ? new Intl.ListFormat(locale, { type: "conjunction" }) : null;
  const join = (names) => (list ? list.format(names) : names.join(", "));
  const tomorrow = addDays(today, 1);
  const groups = { today: [], tomorrow: [], window: [] };
  const soon = new Map();
  for (const view of views) {
    const pickup = view.pickups.find((item) => !item.kind || item.kind === "emptying");
    if (!pickup) continue;
    if (pickup.date === today) groups.today.push({ view, pickup });
    else if (pickup.date === tomorrow) {
      if (advance >= 1) groups.tomorrow.push({ view, pickup });
    } else if (pickup.date > today && daysBetween(today, pickup.date) <= advance) {
      if (!soon.has(pickup.date)) soon.set(pickup.date, []);
      soon.get(pickup.date).push({ view, pickup });
    } else if (pickup.date < today && pickup.last_day && pickup.last_day >= today) {
      groups.window.push({ view, pickup });
    }
  }
  const result = [];
  const advice = (items, binsText) => {
    const texts = [];
    if (items.some((item) => !item.view.tank)) texts.push(binsText);
    if (items.some((item) => METAL.has(item.view.waste))) texts.push(strings.metalBox);
    if (items.some((item) => item.view.tank)) texts.push(strings.lidBy6);
    return texts.join(" ");
  };
  if (groups.today.length) {
    result.push({
      tone: "today",
      title: format(strings.todayTitle, { names: join(groups.today.map((item) => item.view.name)) }),
      // Before six in the morning there is still time to put the bins out.
      text: hour < 6 ? advice(groups.today, strings.binsToday) : "",
      views: groups.today.map((item) => item.view),
    });
  }
  if (groups.tomorrow.length) {
    result.push({
      tone: "tomorrow",
      title: format(strings.tomorrowTitle, {
        names: join(groups.tomorrow.map((item) => item.view.name)),
      }),
      text: advice(groups.tomorrow, strings.binsBy6),
      views: groups.tomorrow.map((item) => item.view),
    });
  }
  for (const date of [...soon.keys()].sort()) {
    const items = soon.get(date);
    result.push({
      tone: "soon",
      title: format(strings.soonTitle, {
        when: capitalize(countdown(daysBetween(today, date), strings, locale)),
        names: join(items.map((item) => item.view.name)),
      }),
      text: capitalize(shortDate(date, today, locale)),
      views: items.map((item) => item.view),
    });
  }
  if (groups.window.length) {
    const last = groups.window.map((item) => item.pickup.last_day).sort().pop();
    result.push({
      tone: "window",
      title: format(strings.windowTitle, { names: join(groups.window.map((item) => item.view.name)) }),
      text: format(strings.windowText, { date: shortDate(last, today, locale) }),
      views: groups.window.map((item) => item.view),
    });
  }
  return result;
}

// The coming pickups of all containers, a row per day.
function upcomingDays(views, today) {
  const days = new Map();
  for (const view of views) {
    for (const pickup of view.pickups) {
      const day = pickup.date < today ? today : pickup.date;
      if (!days.has(day)) days.set(day, []);
      days.get(day).push({ view, pickup });
    }
  }
  return [...days.entries()]
    .sort(([a], [b]) => (a < b ? -1 : 1))
    .map(([date, items]) => ({ date, items }));
}

// The pickups on one day of the calendar, windows included.
function pickupsOn(views, date) {
  const items = [];
  for (const view of views) {
    for (const pickup of view.pickups) {
      if (pickup.date === date || (pickup.last_day && pickup.date < date && date <= pickup.last_day)) {
        items.push({ view, pickup, starts: pickup.date === date });
      }
    }
  }
  return items;
}

function firstWeekday(hass, locale) {
  const setting = hass && hass.locale && hass.locale.first_weekday;
  const days = ["sunday", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday"];
  if (setting && days.includes(setting)) return days.indexOf(setting);
  try {
    const info = new Intl.Locale(locale);
    const weekInfo = info.getWeekInfo ? info.getWeekInfo() : info.weekInfo;
    if (weekInfo && weekInfo.firstDay) return weekInfo.firstDay % 7;
  } catch (err) {
    // An unknown language: weeks start on Monday, like in Sweden.
  }
  return 1;
}

const CARD_STYLE = `
  :host {
    --srv-green: #006822;
    --srv-green-bright: #009b34;
    --srv-pic-background: color-mix(in srgb, #efeae3 88%, var(--card-background-color, #fff));
  }
  ha-card { overflow: hidden; }
  button { font: inherit; color: inherit; }
  .header { display: flex; align-items: center; gap: 12px; padding: 16px 16px 0; }
  .mark { flex: none; width: 40px; height: 40px; border-radius: 12px; background: var(--srv-green); display: grid; place-items: center; }
  .mark svg { width: 24px; height: 24px; }
  .header-text { min-width: 0; }
  .title { font-size: 1.15rem; font-weight: 600; line-height: 1.3; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .subtitle { color: var(--secondary-text-color); font-size: 0.85rem; }
  .content { display: flex; flex-direction: column; gap: 16px; padding: 16px; }
  .message { color: var(--secondary-text-color); }

  .banner { display: flex; align-items: center; gap: 12px; padding: 12px 14px; border-radius: 12px; background: var(--srv-green); color: #fff; }
  .banner.window, .banner.soon { background: color-mix(in srgb, #4974a5 16%, var(--card-background-color, #fff)); color: var(--primary-text-color); }
  .banner .pics { display: flex; flex: none; }
  .banner .pics .pic + .pic { margin-left: -14px; }
  .banner .pics .pic { box-shadow: 0 0 0 2px var(--srv-green); }
  .banner.window .pics .pic, .banner.soon .pics .pic { box-shadow: 0 0 0 2px var(--card-background-color, #fff); }
  .banner-title { font-weight: 600; }
  .banner-text { font-size: 0.85rem; opacity: 0.9; margin-top: 2px; }

  .pic { flex: none; width: var(--size); height: var(--size); border-radius: 50%; background: var(--srv-pic-background); overflow: hidden; display: block; }
  .pic img { width: 100%; height: 100%; display: block; }

  .tiles { display: grid; grid-template-columns: repeat(auto-fill, minmax(132px, 1fr)); gap: 10px; }
  .tile { display: flex; flex-direction: column; align-items: center; gap: 6px; padding: 12px 8px; border-radius: 14px; cursor: pointer; text-align: center;
    background: color-mix(in srgb, var(--accent) 9%, var(--card-background-color, #fff));
    border: 1px solid color-mix(in srgb, var(--accent) 24%, transparent); }
  .tile:focus-visible, .row:focus-visible, .day:focus-visible, .nav:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 2px; }
  .tile .name { font-weight: 600; font-size: 0.95rem; line-height: 1.25; }
  .type { color: var(--secondary-text-color); font-size: 0.78rem; line-height: 1.25; }
  .date { color: var(--secondary-text-color); font-size: 0.85rem; }

  .rows { display: flex; flex-direction: column; }
  .row { display: flex; align-items: center; gap: 12px; padding: 8px 4px; border: none; background: none; cursor: pointer; text-align: start; border-top: 1px solid var(--divider-color); }
  .row:first-child { border-top: none; }
  .row .text { flex: 1; min-width: 0; }
  .row .name { font-weight: 600; }
  .row .end { text-align: end; display: flex; flex-direction: column; align-items: flex-end; gap: 4px; }

  .pill { display: inline-block; padding: 3px 10px; border-radius: 999px; font-size: 0.8rem; font-weight: 600; white-space: nowrap;
    background: color-mix(in srgb, var(--accent, var(--srv-green)) 18%, transparent); }
  .pill.now { background: var(--srv-green); color: #fff; }
  .pill.off { background: color-mix(in srgb, var(--secondary-text-color) 14%, transparent); color: var(--secondary-text-color); }

  h3 { margin: 0 0 6px; font-size: 0.95rem; font-weight: 600; }
  .upcoming-day { display: flex; gap: 12px; align-items: center; padding: 8px 0; border-top: 1px solid var(--divider-color); }
  .upcoming-day:first-of-type { border-top: none; }
  .datebox { flex: none; width: 48px; text-align: center; border-radius: 10px; padding: 4px 0; background: color-mix(in srgb, var(--srv-green) 10%, transparent); line-height: 1.15; }
  .datebox .weekday, .datebox .month { font-size: 0.7rem; text-transform: uppercase; color: var(--secondary-text-color); }
  .datebox .number { font-size: 1.2rem; font-weight: 700; }
  .what { flex: 1; min-width: 0; display: flex; flex-wrap: wrap; gap: 4px 12px; }
  .chip { display: inline-flex; align-items: center; gap: 6px; font-size: 0.9rem; }
  .chip .job { color: var(--secondary-text-color); font-size: 0.8rem; }

  .month-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 4px; }
  .month-head h3 { margin: 0; }
  .nav { width: 32px; height: 32px; border-radius: 50%; border: none; background: none; cursor: pointer; font-size: 1.2rem; line-height: 1; }
  .nav:hover { background: color-mix(in srgb, var(--primary-text-color) 8%, transparent); }
  .grid { display: grid; grid-template-columns: repeat(7, 1fr); gap: 2px; text-align: center; }
  .weekday-name { font-size: 0.7rem; text-transform: uppercase; color: var(--secondary-text-color); padding: 4px 0; }
  .day { position: relative; border: none; background: none; cursor: pointer; padding: 4px 0 6px; border-radius: 8px; min-height: 38px; font-size: 0.85rem; }
  .day.other { opacity: 0.4; }
  .day.window { background: color-mix(in srgb, var(--accent) 14%, transparent); }
  .day.today .number { background: var(--srv-green); color: #fff; }
  .day.selected { outline: 2px solid var(--srv-green-bright); }
  .day .number { display: inline-block; min-width: 22px; line-height: 22px; border-radius: 11px; }
  .dots { display: flex; justify-content: center; gap: 2px; height: 6px; margin-top: 2px; }
  .dot { width: 6px; height: 6px; border-radius: 50%; background: var(--accent); }
  .day-details { margin-top: 8px; display: flex; flex-direction: column; gap: 6px; font-size: 0.9rem; }
`;

// A white bin with a tick: the mark of the integration.
const MARK = `<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="#fff" d="M6 6.5h12l-1.3 13.2a1.5 1.5 0 0 1-1.5 1.3H8.8a1.5 1.5 0 0 1-1.5-1.3z"/><rect x="5" y="4" width="14" height="2.5" rx="1.2" fill="#fff"/><rect x="9" y="2.2" width="6" height="1.6" rx=".8" fill="#fff" opacity=".7"/><circle cx="12" cy="13.5" r="3.6" fill="#006822"/><path d="m10.4 13.6 1.1 1.1 2.2-2.3" fill="none" stroke="#fff" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"/></svg>`;

class SrvBaseCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._config = {};
    this._hass = null;
    this._signature = "";
    this.shadowRoot.addEventListener("click", (event) => this._onClick(event));
  }

  set hass(hass) {
    this._hass = hass;
    this._update();
  }

  get hass() {
    return this._hass;
  }

  _strings() {
    return CARD_STRINGS[hassLanguage(this._hass)];
  }

  _onClick(event) {
    const path = event.composedPath ? event.composedPath() : [event.target];
    for (const element of path) {
      const data = element && element.dataset;
      if (!data) continue;
      if (data.entity) {
        this._moreInfo(data.entity);
        return;
      }
      if (data.month) {
        this._monthOffset = (this._monthOffset || 0) + Number(data.month);
        this._selected = null;
        this._update(true);
        return;
      }
      if (data.day) {
        this._selected = this._selected === data.day ? null : data.day;
        this._update(true);
        return;
      }
    }
  }

  _moreInfo(entityId) {
    this.dispatchEvent(
      new CustomEvent("hass-more-info", { detail: { entityId }, bubbles: true, composed: true })
    );
  }

  // Draws the card again only when something it shows has changed.
  _update(force = false) {
    if (!this._hass) return;
    const { html, signature } = this._build();
    if (!force && signature === this._signature) return;
    this._signature = signature;
    this.shadowRoot.innerHTML = `<style>${CARD_STYLE}</style>${html}`;
  }
}

class SrvAtervinningCard extends SrvBaseCard {
  constructor() {
    super();
    this._monthOffset = 0;
    this._selected = null;
  }

  static getConfigElement() {
    return document.createElement("srv-atervinning-card-editor");
  }

  static getStubConfig(hass) {
    const device = srvDevices(hass)[0];
    return { device_id: device ? device.id : "" };
  }

  setConfig(config) {
    if (!config) throw new Error("Invalid configuration");
    const upcoming = Number(config.upcoming);
    this._config = {
      device_id: config.device_id || "",
      title: config.title || "",
      show_header: config.show_header !== false,
      layout: ["tiles", "list", "none"].includes(config.layout) ? config.layout : "tiles",
      show_banner: config.show_banner !== false,
      upcoming: Number.isFinite(upcoming) && upcoming >= 0 ? Math.floor(upcoming) : 5,
      show_calendar: config.show_calendar === true,
      hide: Array.isArray(config.hide) ? config.hide.map(String) : [],
    };
    this._signature = "";
    this._update();
  }

  getCardSize() {
    const config = this._config;
    let size = config.show_header ? 1 : 0;
    size += config.show_banner ? 1 : 0;
    size += config.layout === "tiles" ? 4 : config.layout === "list" ? 3 : 0;
    size += Math.ceil((config.upcoming || 0) / 2);
    size += config.show_calendar ? 6 : 0;
    return Math.max(size, 2);
  }

  getGridOptions() {
    return { columns: 12, min_columns: 6 };
  }

  _device() {
    const devices = (this._hass && this._hass.devices) || {};
    if (this._config.device_id && devices[this._config.device_id]) {
      return devices[this._config.device_id];
    }
    return srvDevices(this._hass)[0] || null;
  }

  _build() {
    const hass = this._hass;
    const config = this._config;
    const strings = this._strings();
    const locale = hassLocale(hass);
    const { today, hour } = clock(hass);
    const device = this._device();
    const states = containerStates(hass, device);
    const advance = advanceDays(hass, device);
    const signature = JSON.stringify([
      locale,
      today,
      hour < 6,
      deviceName(device),
      advance,
      states.map((state) => [state.entity_id, state.state, state.attributes]),
      this._monthOffset,
      this._selected,
      config,
    ]);
    if (!device) {
      return {
        signature,
        html: `<ha-card><div class="content message">${escapeHtml(strings.noDevice)}</div></ha-card>`,
      };
    }

    const hidden = new Set(config.hide);
    const views = states
      .filter((state) => !hidden.has(state.entity_id))
      .map((state) => containerView(state, device, today))
      .sort((a, b) => {
        if (a.date === b.date) return a.name.localeCompare(b.name, locale);
        if (!a.date) return 1;
        if (!b.date) return -1;
        return a.date < b.date ? -1 : 1;
      });

    const parts = [];
    if (config.show_banner) parts.push(this._bannerHtml(views, today, hour, advance, strings, locale));
    if (config.layout === "tiles") parts.push(this._tilesHtml(views, today, strings, locale));
    if (config.layout === "list") parts.push(this._listHtml(views, today, strings, locale));
    if (config.upcoming > 0) parts.push(this._upcomingHtml(views, today, strings, locale));
    if (config.show_calendar) parts.push(this._calendarHtml(views, today, strings, locale));

    const title = config.title || deviceName(device);
    const subtitle = [device.model, "SRV \u00e5tervinning"].filter(Boolean).join(" \u00b7 ");
    const header = config.show_header
      ? `<div class="header"><span class="mark">${MARK}</span><div class="header-text"><div class="title">${escapeHtml(
          title
        )}</div><div class="subtitle">${escapeHtml(subtitle)}</div></div></div>`
      : "";
    return {
      signature,
      html: `<ha-card>${header}<div class="content">${parts.join("")}</div></ha-card>`,
    };
  }

  _bannerHtml(views, today, hour, advance, strings, locale) {
    return banners(views, today, hour, advance, strings, locale)
      .map(
        (banner) => `<div class="banner ${banner.tone}" role="status">
          <span class="pics">${banner.views.map((view) => pictureHtml(view, 44)).join("")}</span>
          <div><div class="banner-title">${escapeHtml(banner.title)}</div>${
            banner.text ? `<div class="banner-text">${escapeHtml(banner.text)}</div>` : ""
          }</div></div>`
      )
      .join("");
  }

  _tilesHtml(views, today, strings, locale) {
    if (!views.length) return "";
    const tiles = views.map((view) => {
      const pill = nextPill(view, today, strings, locale);
      return `<button class="tile" style="--accent:${view.color}" data-entity="${escapeHtml(view.entityId)}">
        ${pictureHtml(view, 80)}
        <span class="name">${escapeHtml(view.name)}</span>
        ${view.type ? `<span class="type">${escapeHtml(view.type)}</span>` : ""}
        <span class="date">${escapeHtml(nextDateText(view, today, strings, locale))}</span>
        <span class="pill ${pill.tone}">${escapeHtml(pill.text)}</span>
      </button>`;
    });
    return `<div class="tiles">${tiles.join("")}</div>`;
  }

  _listHtml(views, today, strings, locale) {
    if (!views.length) return "";
    const rows = views.map((view) => {
      const pill = nextPill(view, today, strings, locale);
      return `<button class="row" style="--accent:${view.color}" data-entity="${escapeHtml(view.entityId)}">
        ${pictureHtml(view, 44)}
        <span class="text"><div class="name">${escapeHtml(view.name)}</div>${
          view.type ? `<div class="type">${escapeHtml(view.type)}</div>` : ""
        }</span>
        <span class="end"><span class="pill ${pill.tone}">${escapeHtml(pill.text)}</span><span class="date">${escapeHtml(
          nextDateText(view, today, strings, locale)
        )}</span></span>
      </button>`;
    });
    return `<div class="rows">${rows.join("")}</div>`;
  }

  _upcomingHtml(views, today, strings, locale) {
    const days = upcomingDays(views, today).slice(0, this._config.upcoming);
    if (!days.length) return "";
    const rows = days.map(({ date, items }) => {
      const chips = items.map(({ view, pickup }) => {
        const notes = [];
        const job = jobText(pickup, strings);
        if (job) notes.push(job);
        if (pickup.last_day) {
          notes.push(format(strings.until, { date: shortDate(pickup.last_day, today, locale) }));
        }
        return `<span class="chip">${pictureHtml(view, 24)}<span>${escapeHtml(view.name)}${
          notes.length ? ` <span class="job">${escapeHtml(notes.join(", "))}</span>` : ""
        }</span></span>`;
      });
      const days = daysBetween(today, date);
      return `<div class="upcoming-day">
        <div class="datebox"><div class="weekday">${escapeHtml(
          formatDate(date, locale, { weekday: "short" }).replace(/\.$/, "")
        )}</div><div class="number">${escapeHtml(
          formatDate(date, locale, { day: "numeric" })
        )}</div><div class="month">${escapeHtml(
          formatDate(date, locale, { month: "short" }).replace(/\.$/, "")
        )}</div></div>
        <div class="what">${chips.join("")}</div>
        <span class="pill ${days <= 1 ? "now" : ""}">${escapeHtml(countdown(days, strings, locale))}</span>
      </div>`;
    });
    return `<div class="upcoming"><h3>${escapeHtml(strings.upcoming)}</h3>${rows.join("")}</div>`;
  }

  _calendarHtml(views, today, strings, locale) {
    const [year, month] = today.split("-").map(Number);
    const first = new Date(Date.UTC(year, month - 1 + this._monthOffset, 1));
    const firstIso = isoOf(first);
    const monthKey = firstIso.slice(0, 7);
    const startDay = firstWeekday(this._hass, locale);
    const lead = (first.getUTCDay() - startDay + 7) % 7;
    const start = addDays(firstIso, -lead);

    const names = [];
    for (let index = 0; index < 7; index += 1) {
      names.push(
        `<div class="weekday-name">${escapeHtml(
          formatDate(addDays(start, index), locale, { weekday: "narrow" })
        )}</div>`
      );
    }

    const cells = [];
    const weeks = Math.ceil((lead + daysBetween(firstIso, isoOf(new Date(Date.UTC(year, month + this._monthOffset, 1))))) / 7);
    for (let index = 0; index < weeks * 7; index += 1) {
      const date = addDays(start, index);
      const items = pickupsOn(views, date);
      const starting = items.filter((item) => item.starts);
      const inWindow = items.find((item) => item.pickup.last_day);
      const classes = ["day"];
      if (date.slice(0, 7) !== monthKey) classes.push("other");
      if (date === today) classes.push("today");
      if (date === this._selected) classes.push("selected");
      if (inWindow) classes.push("window");
      const accent = inWindow ? ` style="--accent:${inWindow.view.color}"` : "";
      const dots = starting
        .map((item) => `<span class="dot" style="--accent:${item.view.color}"></span>`)
        .join("");
      const label = [
        formatDate(date, locale, { weekday: "long", day: "numeric", month: "long" }),
        ...items.map((item) => item.view.name),
      ].join(", ");
      cells.push(
        `<button class="${classes.join(" ")}"${accent} data-day="${date}" aria-label="${escapeHtml(
          label
        )}"><span class="number">${Number(date.slice(8))}</span><div class="dots">${dots}</div></button>`
      );
    }

    let details = "";
    if (this._selected) {
      const items = pickupsOn(views, this._selected);
      details = `<div class="day-details"><strong>${escapeHtml(
        capitalize(formatDate(this._selected, locale, { weekday: "long", day: "numeric", month: "long" }))
      )}</strong>${
        items.length
          ? items
              .map(({ view, pickup }) => {
                const notes = [jobText(pickup, strings)];
                if (pickup.last_day) {
                  notes.push(
                    rangeDate(pickup.date, pickup.last_day, today, locale)
                  );
                }
                const note = notes.filter(Boolean).join(", ");
                return `<span class="chip">${pictureHtml(view, 24)}<span>${escapeHtml(view.name)}${
                  note ? ` <span class="job">${escapeHtml(note)}</span>` : ""
                }</span></span>`;
              })
              .join("")
          : `<span class="message">${escapeHtml(strings.nothingThatDay)}</span>`
      }</div>`;
    }

    const title = capitalize(formatDate(firstIso, locale, { month: "long", year: "numeric" }));
    return `<div class="calendar">
      <div class="month-head">
        <button class="nav" data-month="-1" aria-label="${escapeHtml(strings.previousMonth)}">\u2039</button>
        <h3>${escapeHtml(title)}</h3>
        <button class="nav" data-month="1" aria-label="${escapeHtml(strings.nextMonth)}">\u203a</button>
      </div>
      <div class="grid">${names.join("")}${cells.join("")}</div>${details}
    </div>`;
  }
}

class SrvAtervinningBinCard extends SrvBaseCard {
  static getConfigElement() {
    return document.createElement("srv-atervinning-bin-card-editor");
  }

  static getStubConfig(hass) {
    const device = srvDevices(hass)[0];
    const state = containerStates(hass, device)[0];
    return { entity: state ? state.entity_id : "" };
  }

  setConfig(config) {
    if (!config) throw new Error("Invalid configuration");
    this._config = { entity: config.entity || "", name: config.name || "" };
    this._signature = "";
    this._update();
  }

  getCardSize() {
    return 2;
  }

  getGridOptions() {
    return { columns: 6, min_columns: 4 };
  }

  _build() {
    const hass = this._hass;
    const strings = this._strings();
    const locale = hassLocale(hass);
    const { today } = clock(hass);
    const state = hass.states[this._config.entity];
    const entry = (hass.entities || {})[this._config.entity];
    const device = entry && (hass.devices || {})[entry.device_id];
    const signature = JSON.stringify([locale, today, this._config, state && state.state, state && state.attributes]);
    if (!isContainer(state)) {
      return {
        signature,
        html: `<ha-card><div class="content message">${escapeHtml(strings.noEntity)}</div></ha-card>`,
      };
    }
    const view = containerView(state, device, today);
    const pill = nextPill(view, today, strings, locale);
    const name = this._config.name || view.name;
    return {
      signature,
      html: `<ha-card><button class="row single" style="--accent:${view.color}" data-entity="${escapeHtml(view.entityId)}">
        ${pictureHtml(view, 64)}
        <span class="text"><div class="name">${escapeHtml(name)}</div><div class="date">${escapeHtml(
          nextDateText(view, today, strings, locale)
        )}</div></span>
        <span class="pill ${pill.tone}">${escapeHtml(pill.text)}</span>
      </button></ha-card>
      <style>.single { width: 100%; padding: 12px 16px; box-sizing: border-box; }</style>`,
    };
  }
}

// --- Editors -----------------------------------------------------------------

const EDITOR_STYLE = `
  .editor { display: flex; flex-direction: column; gap: 14px; padding: 8px 0; }
  .field { display: flex; flex-direction: column; gap: 5px; }
  .field > span, legend { font-size: 12px; font-weight: 600; color: var(--secondary-text-color); }
  select, input[type="text"], input[type="number"] { padding: 8px 10px; border-radius: 6px; border: 1px solid var(--divider-color, #ccc);
    background: var(--card-background-color, #fff); color: var(--primary-text-color); font: inherit; }
  label.check { display: flex; align-items: center; gap: 8px; }
  fieldset { border: 1px solid var(--divider-color, #ccc); border-radius: 6px; padding: 8px 10px; display: flex; flex-direction: column; gap: 6px; }
`;

class SrvBaseEditor extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._config = {};
    this._hass = null;
    this._drawn = "";
  }

  setConfig(config) {
    this._config = { ...config };
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    this._render();
  }

  _strings() {
    return CARD_STRINGS[hassLanguage(this._hass)];
  }

  _change(changes) {
    const config = { ...this._config, ...changes };
    for (const [key, value] of Object.entries(changes)) {
      if (value === "" || value === undefined) delete config[key];
    }
    this._config = config;
    this.dispatchEvent(
      new CustomEvent("config-changed", { detail: { config }, bubbles: true, composed: true })
    );
  }

  // Draws the form again only when its choices change, so a field keeps
  // the focus while the user types in it.
  _draw(html, key) {
    if (key === this._drawn) return false;
    this._drawn = key;
    this.shadowRoot.innerHTML = `<style>${EDITOR_STYLE}</style><div class="editor">${html}</div>`;
    return true;
  }
}

class SrvAtervinningCardEditor extends SrvBaseEditor {
  constructor() {
    super();
    // The containers to show: one listener for all their checkboxes.
    this.shadowRoot.addEventListener("change", (event) => {
      const entityId = event.target && event.target.dataset && event.target.dataset.hide;
      if (!entityId) return;
      const hide = new Set(Array.isArray(this._config.hide) ? this._config.hide : []);
      if (event.target.checked) hide.delete(entityId);
      else hide.add(entityId);
      this._change({ hide: hide.size ? [...hide] : undefined });
    });
  }

  _render() {
    if (!this._hass) return;
    const strings = this._strings();
    const text = (key) => escapeHtml(strings[key]);
    const devices = srvDevices(this._hass);
    const config = this._config;
    const deviceId =
      config.device_id && (this._hass.devices || {})[config.device_id]
        ? config.device_id
        : devices[0]
          ? devices[0].id
          : "";
    const device = (this._hass.devices || {})[deviceId];
    const states = containerStates(this._hass, device);
    const hidden = new Set(Array.isArray(config.hide) ? config.hide : []);
    const layout = config.layout || "tiles";
    const upcoming = config.upcoming === undefined ? 5 : config.upcoming;
    const key = JSON.stringify([
      hassLanguage(this._hass),
      devices.map((item) => [item.id, deviceName(item)]),
      states.map((state) => [state.entity_id, state.attributes.friendly_name]),
      deviceId,
      config.show_header,
      layout,
      config.show_banner,
      config.show_calendar,
      [...hidden],
    ]);
    const option = (value, label, selected) =>
      `<option value="${escapeHtml(value)}"${selected ? " selected" : ""}>${escapeHtml(label)}</option>`;
    const drawn = this._draw(
      `
      <label class="field"><span>${text("address")}</span>
        <select id="device">${
          devices.length
            ? devices.map((item) => option(item.id, deviceName(item) || item.id, item.id === deviceId)).join("")
            : option("", strings.noAddresses, true)
        }</select></label>
      <label class="field"><span>${text("title")}</span>
        <input id="title" type="text" value="${escapeHtml(config.title || "")}" placeholder="${escapeHtml(
          deviceName(device)
        )}"></label>
      <label class="check"><input id="show_header" type="checkbox"${
        config.show_header !== false ? " checked" : ""
      }>${text("showHeader")}</label>
      <label class="check"><input id="show_banner" type="checkbox"${
        config.show_banner !== false ? " checked" : ""
      }>${text("showBanner")}</label>
      <label class="field"><span>${text("layout")}</span>
        <select id="layout">${option("tiles", strings.tiles, layout === "tiles")}${option(
          "list",
          strings.list,
          layout === "list"
        )}${option("none", strings.hidden, layout === "none")}</select></label>
      <label class="field"><span>${text("upcomingCount")}</span>
        <input id="upcoming" type="number" min="0" max="30" value="${escapeHtml(upcoming)}"></label>
      <label class="check"><input id="show_calendar" type="checkbox"${
        config.show_calendar ? " checked" : ""
      }>${text("showCalendar")}</label>
      ${
        states.length
          ? `<fieldset><legend>${text("containers")}</legend>${states
              .map(
                (state) =>
                  `<label class="check"><input type="checkbox" data-hide="${escapeHtml(state.entity_id)}"${
                    hidden.has(state.entity_id) ? "" : " checked"
                  }>${escapeHtml(containerName(state, device))}</label>`
              )
              .join("")}</fieldset>`
          : ""
      }`,
      key
    );
    if (!drawn) return;

    const root = this.shadowRoot;
    root.getElementById("device").addEventListener("change", (event) => {
      this._change({ device_id: event.target.value, hide: undefined });
    });
    root.getElementById("title").addEventListener("input", (event) => {
      this._change({ title: event.target.value });
    });
    root.getElementById("layout").addEventListener("change", (event) => {
      this._change({ layout: event.target.value === "tiles" ? undefined : event.target.value });
    });
    root.getElementById("upcoming").addEventListener("change", (event) => {
      const value = Number(event.target.value);
      this._change({ upcoming: Number.isFinite(value) && value !== 5 ? Math.max(0, value) : undefined });
    });
    for (const [id, onByDefault] of [
      ["show_header", true],
      ["show_banner", true],
      ["show_calendar", false],
    ]) {
      root.getElementById(id).addEventListener("change", (event) => {
        this._change({ [id]: event.target.checked === onByDefault ? undefined : event.target.checked });
      });
    }
  }
}

class SrvAtervinningBinCardEditor extends SrvBaseEditor {
  _render() {
    if (!this._hass) return;
    const strings = this._strings();
    const text = (key) => escapeHtml(strings[key]);
    const choices = [];
    for (const device of srvDevices(this._hass)) {
      for (const state of containerStates(this._hass, device)) {
        choices.push({
          entityId: state.entity_id,
          label: `${containerName(state, device)} \u00b7 ${deviceName(device)}`,
        });
      }
    }
    const config = this._config;
    const key = JSON.stringify([hassLanguage(this._hass), choices, config.entity]);
    const drawn = this._draw(
      `
      <label class="field"><span>${text("container")}</span>
        <select id="entity">${
          choices.length
            ? choices
                .map(
                  (choice) =>
                    `<option value="${escapeHtml(choice.entityId)}"${
                      choice.entityId === config.entity ? " selected" : ""
                    }>${escapeHtml(choice.label)}</option>`
                )
                .join("")
            : `<option value="">${text("noAddresses")}</option>`
        }</select></label>
      <label class="field"><span>${text("name")}</span>
        <input id="name" type="text" value="${escapeHtml(config.name || "")}"></label>`,
      key
    );
    if (!drawn) return;
    this.shadowRoot.getElementById("entity").addEventListener("change", (event) => {
      this._change({ entity: event.target.value });
    });
    this.shadowRoot.getElementById("name").addEventListener("input", (event) => {
      this._change({ name: event.target.value });
    });
  }
}

const define = (name, element) => {
  if (!customElements.get || !customElements.get(name)) customElements.define(name, element);
};

define("srv-atervinning-card", SrvAtervinningCard);
define("srv-atervinning-card-editor", SrvAtervinningCardEditor);
define("srv-atervinning-bin-card", SrvAtervinningBinCard);
define("srv-atervinning-bin-card-editor", SrvAtervinningBinCardEditor);

const pageStrings =
  CARD_STRINGS[cardLanguage(typeof document === "undefined" ? "" : document.documentElement.lang)];

window.customCards = window.customCards || [];
window.customCards.push(
  {
    type: "srv-atervinning-card",
    name: pageStrings.overviewName,
    description: pageStrings.overviewDescription,
    preview: true,
    documentationURL: "https://github.com/mattsfalco/srv-atervinning",
  },
  {
    type: "srv-atervinning-bin-card",
    name: pageStrings.binName,
    description: pageStrings.binDescription,
    preview: true,
    documentationURL: "https://github.com/mattsfalco/srv-atervinning",
  }
);

console.info(
  `%c SRV-ATERVINNING-CARD %c v${CARD_VERSION} `,
  "color: #ffffff; background: #006822; font-weight: 700;",
  "color: #006822; background: #efeae3; font-weight: 700;"
);
