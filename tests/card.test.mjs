// Run with: node --test tests/card.test.mjs
//
// The cards run in a small fake of the browser, on what the integration
// shows for the address in the fixtures: tests/fixtures/card_<language>.json,
// which tests/test_frontend.py checks against the integration.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import vm from "node:vm";

const CARD = new URL(
  "../custom_components/srv_atervinning/frontend/srv-atervinning-card.js",
  import.meta.url
);
// The card adds its version to the address of every picture.
const { version: VERSION } = JSON.parse(
  readFileSync(
    new URL("../custom_components/srv_atervinning/manifest.json", import.meta.url),
    "utf8"
  )
);
const fixture = (language) =>
  JSON.parse(readFileSync(new URL(`./fixtures/card_${language}.json`, import.meta.url), "utf8"));

// Just enough of the DOM for the cards to render into.
class FakeElement {
  constructor() {
    this.children = new Map();
    this.listeners = {};
    this.events = [];
    this.renders = 0;
  }
  attachShadow() {
    this.shadowRoot = new FakeElement();
  }
  // Like in a browser, new markup replaces the elements inside.
  get innerHTML() {
    return this.html ?? "";
  }
  set innerHTML(html) {
    this.html = html;
    this.renders += 1;
    this.children = new Map();
  }
  getElementById(id) {
    if (!this.children.has(id)) this.children.set(id, new FakeElement());
    return this.children.get(id);
  }
  addEventListener(type, listener) {
    (this.listeners[type] ??= []).push(listener);
  }
  dispatchEvent(event) {
    this.events.push(event);
  }
  fire(type, event = {}) {
    for (const listener of this.listeners[type] ?? []) {
      listener({ type, preventDefault() {}, ...event });
    }
  }
}

function makeRegistry() {
  const elements = new Map();
  return {
    elements,
    define: (name, cls) => elements.set(name, cls),
    get: (name) => elements.get(name),
  };
}

// Runs the card on a page where the app has not started. startApp() then does
// what the Home Assistant frontend does: it puts a new registry and a new
// HTMLElement in place of the first ones, and defines <home-assistant>.
function open({ now = "2026-12-07T17:30:00+01:00", pageLanguage } = {}) {
  const fixed = Date.parse(now);
  class FixedDate extends Date {
    constructor(...args) {
      super(...(args.length ? args : [fixed]));
    }
    static now() {
      return fixed;
    }
  }
  const first = makeRegistry();
  const second = makeRegistry();
  const app = Promise.withResolvers();
  const whenDefined = (name) => {
    assert.equal(name, "home-assistant");
    return app.promise;
  };
  const context = vm.createContext({
    HTMLElement: class {},
    Date: FixedDate,
    console: { info() {} },
    customElements: { ...first, whenDefined },
    window: {},
    CustomEvent: class {
      constructor(type, init) {
        this.type = type;
        Object.assign(this, init);
      }
    },
    ...(pageLanguage ? { document: { documentElement: { lang: pageLanguage } } } : {}),
  });
  // The browser runs the card as a module, where await works at the top level.
  // Here it runs inside an async function instead.
  const done = vm.runInContext(`(async () => {\n${readFileSync(CARD, "utf8")}\n})()`, context);
  const startApp = async () => {
    context.HTMLElement = FakeElement;
    context.customElements = { ...second, whenDefined };
    app.resolve();
    await done;
  };
  return { first: first.elements, registry: second.elements, context, startApp };
}

async function load(options) {
  const { registry, context, startApp } = open(options);
  await startApp();
  return { registry, context };
}

function makeHass(language = "sv", { timeZone = "Europe/Stockholm", firstWeekday = "language", change } = {}) {
  const data = fixture(language);
  if (change) change(data);
  return {
    ...data,
    language,
    locale: { language, time_zone: "server", first_weekday: firstWeekday },
    config: { time_zone: timeZone },
  };
}

async function render({ type = "srv-atervinning-card", config = {}, language = "sv", now, hass, ...options } = {}) {
  const { registry, context } = await load({ now });
  const card = new (registry.get(type))();
  card.setConfig(config);
  card.hass = hass ?? makeHass(language, options);
  return { card, registry, context, root: card.shadowRoot, html: () => card.shadowRoot.innerHTML };
}

// The text of the markup, without tags, on one line.
const textOf = (html) => html.replace(/<style>[\s\S]*?<\/style>/g, "").replace(/<[^>]+>/g, " ").replace(/\s+/g, " ");
const tiles = (html) => [...html.matchAll(/class="tile"[^>]*data-entity="([^"]+)"/g)].map((match) => match[1]);
const click = (root, ...datasets) =>
  root.fire("click", { composedPath: () => datasets.map((dataset) => ({ dataset })) });

const SV = {
  food: "sensor.exempelvagen_12a_matavfall",
  residual: "sensor.exempelvagen_12a_restavfall",
  paper: "sensor.exempelvagen_12a_pappers_och_plastforpackningar",
  tank: "sensor.exempelvagen_12a_slamtomning_tank_5_kbm",
  septic: "sensor.exempelvagen_12a_slamtomning_slamavskiljare_1_kbm",
};
const EN = {
  food: "sensor.exempelvagen_12a_food_waste",
  tank: "sensor.exempelvagen_12a_sludge_emptying_tank_5_kbm",
};

test("registers the cards and their editors, described in the language of the page", async () => {
  const { registry, context } = await load({ pageLanguage: "sv-SE" });
  for (const name of [
    "srv-atervinning-card",
    "srv-atervinning-card-editor",
    "srv-atervinning-bin-card",
    "srv-atervinning-bin-card-editor",
  ]) {
    assert.ok(registry.has(name), name);
  }
  const cards = context.window.customCards;
  assert.deepEqual(
    JSON.parse(JSON.stringify(cards.map((card) => card.type))),
    ["srv-atervinning-card", "srv-atervinning-bin-card"]
  );
  assert.match(cards[0].description, /påminnelse dagen innan/);
  assert.ok(cards.every((card) => card.preview));
});

test("waits for the app before it defines anything", async () => {
  const { first, registry, context, startApp } = open();
  await new Promise((resolve) => setTimeout(resolve));
  assert.equal(first.size, 0);
  assert.equal(context.window.customCards, undefined);

  await startApp();
  // In the registry and on the HTMLElement of the app, not those before it.
  assert.equal(first.size, 0);
  assert.equal(registry.size, 4);
  for (const element of registry.values()) assert.ok(element.prototype instanceof FakeElement);
  assert.equal(context.window.customCards.length, 2);
});

test("shows a tile per container, the soonest first, with its picture", async () => {
  const { html } = await render();
  assert.deepEqual(tiles(html()), [SV.food, SV.residual, SV.paper, SV.tank, SV.septic]);
  const text = textOf(html());
  assert.match(text, /Exempelvägen 12a/);
  assert.match(text, /137 99 Exempelby · SRV återvinning/);
  // The address is not repeated in every name, and the container moves below it.
  assert.match(text, /Slamtömning Tank 5 kbm 4–10 jan\. 2027 · v\. 1 Om 4 veckor/);
  assert.match(text, /Matavfall Kärl 140 liter brunt Tis 8 dec\. Imorgon/);
  assert.ok(html().includes(`src="/srv_atervinning/images/bin-brown.svg?v=${VERSION}"`));
  assert.ok(html().includes(`src="/srv_atervinning/images/closed-tank.svg?v=${VERSION}"`));
});

test("reminds the evening before to put the bins out", async () => {
  const text = textOf((await render()).html());
  assert.match(text, /Imorgon: Matavfall och Restavfall/);
  assert.match(text, /Ställ ut kärlen ikväll: de ska stå vid hämtstället senast kl\. 06\.00\./);
  assert.doesNotMatch(text, /locket/);
});

test("reminds on the day, with advice until six in the morning", async () => {
  const early = textOf((await render({ now: "2026-12-08T05:30:00+01:00" })).html());
  assert.match(early, /Idag: Matavfall och Restavfall Ställ ut kärlen nu/);
  const late = textOf((await render({ now: "2026-12-08T07:00:00+01:00" })).html());
  assert.match(late, /Idag: Matavfall och Restavfall/);
  assert.doesNotMatch(late, /Ställ ut/);
  assert.doesNotMatch(late, /Imorgon:/);
});

test("asks for a free lid before a tank is emptied", async () => {
  const text = textOf((await render({ language: "en", now: "2027-01-03T18:00:00+01:00" })).html());
  assert.match(text, /Tomorrow: Sludge emptying Make sure the lid is free and easy to reach from 06:00 on the first day\./);
  assert.doesNotMatch(text, /Put the bins out/);
});

test("asks for the metal box to be hung on the glass bin", async () => {
  const paper = "sensor.exempelvagen_12a_paper_and_plastic_packaging";
  const asGlassAndMetal = (data) => {
    Object.assign(data.states[paper].attributes, {
      friendly_name: "Exempelv\u00e4gen 12a Glass and metal packaging",
      waste: "glass_and_metal_packaging",
      picture: "fni-glass-metal",
    });
  };
  const now = "2026-12-14T18:00:00+01:00";
  const text = textOf((await render({ language: "en", now, change: asGlassAndMetal })).html());
  assert.match(
    text,
    /Tomorrow: Glass and metal packaging Put the bins out tonight: they should be at the pickup point by 06:00\. Hang the metal box on the glass bin\./
  );
  assert.doesNotMatch(textOf((await render({ language: "en", now })).html()), /metal box/);
});

test("reminds as many days ahead as the integration is set to", async () => {
  const remind = (days) => (data) => {
    data.states["binary_sensor.exempelvagen_12a_pickup_soon"].attributes.advance_days = days;
  };
  const at = async (days, now) =>
    textOf((await render({ language: "en", now, change: remind(days), config: { layout: "none", upcoming: 0 } })).html());
  const twoDaysBefore = "2026-12-06T18:00:00+01:00";
  assert.match(await at(2, twoDaysBefore), /In 2 days: Food waste and Residual waste Tue, Dec 8/);
  assert.doesNotMatch(await at(2, twoDaysBefore), /Put the bins out/);
  assert.doesNotMatch(await at(1, twoDaysBefore), /Food waste/);
  // A reminder per day, the soonest first.
  assert.match(
    await at(9, twoDaysBefore),
    /In 2 days: Food waste and Residual waste Tue, Dec 8 In 9 days: Paper and plastic packaging Tue, Dec 15/
  );
  // With 0 days there is only a reminder on the day itself.
  assert.doesNotMatch(await at(0, "2026-12-07T18:00:00+01:00"), /Food waste/);
  assert.match(await at(0, "2026-12-08T05:00:00+01:00"), /Today: Food waste/);
});

test("shows a window of days that has begun", async () => {
  const { html } = await render({ language: "en", now: "2027-01-06T10:00:00+01:00" });
  const text = textOf(html());
  assert.match(text, /This week: Sludge emptying Emptied on any day up to and including Sun, Jan 10\./);
  assert.match(text, /Sludge emptying Tank 5 kbm Jan 4 – 10 · week 1 Now/);
  // The window comes first: it is on now.
  assert.equal(tiles(html())[0], EN.tank);
});

test("counts down in days, then weeks, then months", async () => {
  const text = textOf((await render({ language: "en" })).html());
  assert.match(text, /Tomorrow/);
  assert.match(text, /Paper and plastic packaging Kärl 370 liter två fack Tue, Dec 15 In 8 days/);
  assert.match(text, /Jan 4 – 10, 2027 · week 1 In 4 weeks/);
  assert.match(text, /Aug 16 – 22, 2027 · week 33 In 8 months/);
});

test("counts the days where Home Assistant is", async () => {
  const now = "2026-12-07T23:30:00Z";
  assert.match(textOf((await render({ now })).html()), /Idag: Matavfall/);
  assert.match(textOf((await render({ now, timeZone: "America/New_York" })).html()), /Imorgon: Matavfall/);
});

test("lists the coming days, as many as asked for", async () => {
  const two = (await render({ config: { upcoming: 2 } })).html();
  assert.equal(two.match(/class="upcoming-day"/g).length, 2);
  const text = textOf((await render({ config: { upcoming: 4 } })).html());
  assert.match(text, /Kommande hämtningar/);
  assert.match(text, /TIS 8 DEC Matavfall Restavfall Imorgon/i);
  assert.match(text, /Slamtömning t\.o\.m\. sön 10 jan\. 2027/);
  assert.doesNotMatch((await render({ config: { upcoming: 0 } })).html(), /class="upcoming-day"/);
});

test("names deliveries and extra emptyings in the list", async () => {
  const { html } = await render({
    change: (data) => {
      data.states[SV.food].attributes.pickups.push(
        { date: "2026-12-08", kind: "delivery" },
        { date: "2026-12-10", kind: "emptying", extra: true },
        { date: "2026-12-11", kind: "takeback" }
      );
    },
  });
  const text = textOf(html());
  assert.match(text, /Matavfall Nytt kärl levereras/);
  assert.match(text, /Matavfall Extra tömning/);
  assert.match(text, /Matavfall Gammalt kärl hämtas/);
  // A delivery is no reason to put the bin out.
  assert.match(text, /Imorgon: Matavfall och Restavfall/);
});

test("hides containers, and shows them as a list or not at all", async () => {
  const hidden = (await render({ config: { hide: [SV.tank] } })).html();
  assert.ok(!hidden.includes(SV.tank));
  assert.doesNotMatch(textOf(hidden), /Tank 5 kbm/);

  const list = (await render({ config: { layout: "list" } })).html();
  assert.equal(list.match(/class="row"/g).length, 5);
  assert.equal(tiles(list).length, 0);

  const none = (await render({ config: { layout: "none", show_banner: false, show_header: false } })).html();
  assert.doesNotMatch(none, /class="(tile|row|banner|header)/);
  assert.match(none, /class="upcoming-day"/);
});

test("browses the month calendar and shows a day", async () => {
  const { root, html } = await render({ language: "en", config: { show_calendar: true, upcoming: 0 } });
  assert.match(textOf(html()), /December 2026/);
  // English weeks start on Sunday, like in the rest of Home Assistant.
  assert.match(textOf(html()), /December 2026 › S M T W T F S 29 30 1/);
  assert.match(html(), /class="day today"[^>]*data-day="2026-12-07"/);

  click(root, { month: "1" });
  assert.match(textOf(html()), /January 2027/);
  for (const day of ["2027-01-04", "2027-01-07", "2027-01-10"]) {
    assert.match(html(), new RegExp(`class="day window"[^>]*data-day="${day}"`));
  }
  assert.doesNotMatch(html(), /class="day window"[^>]*data-day="2027-01-11"/);

  click(root, { day: "2027-01-05" });
  assert.match(textOf(html()), /Tuesday, January 5 Food waste Residual waste Sludge emptying Jan 4 – 10, 2027/);
  click(root, { day: "2027-01-05" });
  assert.doesNotMatch(html(), /class="day-details"/);
  click(root, { day: "2027-01-13" });
  assert.match(textOf(html()), /Nothing is collected on this day\./);

  click(root, { month: "-1" }, {});
  click(root, { month: "-1" });
  assert.match(textOf(html()), /November 2026/);
});

test("starts the weeks on the day the user chose", async () => {
  const sv = textOf((await render({ config: { show_calendar: true } })).html());
  assert.match(sv, /December 2026 › M T O T F L S 30 1 2/);
  const monday = textOf(
    (await render({ language: "en", firstWeekday: "monday", config: { show_calendar: true } })).html()
  );
  assert.match(monday, /December 2026 › M T W T F S S 30 1 2/);
});

test("opens the details of a container on a tap", async () => {
  const { card, root } = await render();
  click(root, {}, { entity: SV.paper });
  assert.equal(card.events.length, 1);
  assert.equal(card.events[0].type, "hass-more-info");
  assert.deepEqual({ ...card.events[0].detail }, { entityId: SV.paper });
  assert.equal(card.events[0].composed, true);
});

test("draws again only when something it shows changes", async () => {
  const { card, root } = await render();
  assert.equal(root.renders, 1);
  card.hass = makeHass("sv");
  assert.equal(root.renders, 1);
  card.hass = makeHass("sv", {
    change: (data) => {
      data.states["binary_sensor.exempelvagen_12a_hamtning_idag"].state = "on";
    },
  });
  assert.equal(root.renders, 1);
  card.hass = makeHass("sv", {
    change: (data) => {
      data.states[SV.paper].attributes.pickups.shift();
    },
  });
  assert.equal(root.renders, 2);
});

test("escapes the names it shows", async () => {
  const text = (await render({
    change: (data) => {
      data.states[SV.food].attributes.friendly_name = 'Exempelvägen 12a <img src=x onerror="alert(1)">';
    },
  })).html();
  assert.ok(!text.includes("<img src=x"));
  assert.ok(text.includes("&lt;img src=x onerror=&quot;alert(1)&quot;&gt;"));
});

test("says when no address is set up, or a sensor is unavailable", async () => {
  const empty = (await render({ hass: { states: {}, entities: {}, devices: {}, language: "en" } })).html();
  assert.match(textOf(empty), /No address from SRV återvinning was found/);

  const text = textOf(
    (await render({
      change: (data) => {
        data.states[SV.paper].state = "unavailable";
        data.states[SV.paper].attributes = { ...data.states[SV.paper].attributes, pickups: [] };
      },
    })).html()
  );
  assert.match(text, /Pappers- och plastförpackningar Kärl 370 liter två fack Ej tillgänglig/);
});

test("falls back to English in other languages", async () => {
  const text = textOf((await render({ hass: { ...makeHass("en"), language: "de", locale: { language: "de" } } })).html());
  assert.match(text, /Tomorrow: Food waste und Residual waste/);
});

test("shows the address the card is set to", async () => {
  const hass = makeHass("sv", {
    change: (data) => {
      data.devices.address.name_by_user = "Sommarstugan";
    },
  });
  const { registry } = await load();
  const card = new (registry.get("srv-atervinning-card"))();
  assert.deepEqual({ ...registry.get("srv-atervinning-card").getStubConfig(hass) }, { device_id: "address" });
  card.setConfig({ device_id: "address", title: "Hemma" });
  card.hass = hass;
  assert.match(textOf(card.shadowRoot.innerHTML), /Hemma 137 99 Exempelby/);
  card.setConfig({ device_id: "address" });
  assert.match(textOf(card.shadowRoot.innerHTML), /Sommarstugan 137 99 Exempelby/);
  assert.ok(card.getCardSize() >= 2);
  assert.deepEqual({ ...card.getGridOptions() }, { columns: 12, min_columns: 6 });
});

test("shows one container on the bin card", async () => {
  const { html, registry } = await render({ type: "srv-atervinning-bin-card", config: { entity: SV.tank } });
  assert.match(textOf(html()), /Slamtömning 4–10 jan\. 2027 · v\. 1 Om 4 veckor/);
  assert.ok(html().includes("closed-tank.svg"));
  assert.deepEqual(
    { ...registry.get("srv-atervinning-bin-card").getStubConfig(makeHass("sv")) },
    { entity: SV.food }
  );

  const named = await render({ type: "srv-atervinning-bin-card", config: { entity: SV.food, name: "Bruna" } });
  assert.match(textOf(named.html()), /Bruna Tis 8 dec\. Imorgon/);

  const none = await render({ type: "srv-atervinning-bin-card", config: {} });
  assert.match(textOf(none.html()), /Välj ett kärl/);
});

test("the editor of the card changes the settings", async () => {
  const { registry } = await load();
  const editor = new (registry.get("srv-atervinning-card-editor"))();
  editor.setConfig({ type: "custom:srv-atervinning-card" });
  editor.hass = makeHass("sv");
  const root = editor.shadowRoot;
  const last = () => editor.events.at(-1).detail.config;
  assert.match(textOf(root.innerHTML), /Adress/);
  assert.match(root.innerHTML, /<option value="address" selected>Exempelvägen 12a<\/option>/);

  root.getElementById("show_banner").fire("change", { target: { checked: false } });
  assert.deepEqual({ ...last() }, { type: "custom:srv-atervinning-card", show_banner: false });
  root.getElementById("show_banner").fire("change", { target: { checked: true } });
  assert.deepEqual({ ...last() }, { type: "custom:srv-atervinning-card" });

  root.getElementById("layout").fire("change", { target: { value: "list" } });
  assert.equal(last().layout, "list");
  root.getElementById("upcoming").fire("change", { target: { value: "3" } });
  assert.equal(last().upcoming, 3);
  root.getElementById("show_calendar").fire("change", { target: { checked: true } });
  assert.equal(last().show_calendar, true);

  root.fire("change", { target: { dataset: { hide: SV.tank }, checked: false } });
  assert.deepEqual([...last().hide], [SV.tank]);
  root.fire("change", { target: { dataset: { hide: SV.tank }, checked: true } });
  assert.equal(last().hide, undefined);

  root.getElementById("device").fire("change", { target: { value: "address" } });
  assert.equal(last().device_id, "address");
});

test("the editor keeps the field the user types in", async () => {
  const { registry } = await load();
  const editor = new (registry.get("srv-atervinning-card-editor"))();
  editor.setConfig({});
  editor.hass = makeHass("en");
  const root = editor.shadowRoot;
  const title = root.getElementById("title");
  const renders = root.renders;
  title.fire("input", { target: { value: "Home" } });
  editor.setConfig({ title: "Home" });
  editor.hass = makeHass("en");
  assert.equal(root.renders, renders);
  assert.equal(root.getElementById("title"), title);
  assert.equal(editor.events.at(-1).detail.config.title, "Home");
});

test("the editor of the bin card lists every container", async () => {
  const { registry } = await load();
  const editor = new (registry.get("srv-atervinning-bin-card-editor"))();
  editor.setConfig({ entity: SV.paper });
  editor.hass = makeHass("sv");
  const html = editor.shadowRoot.innerHTML;
  assert.equal(html.match(/<option /g).length, 5);
  assert.match(html, new RegExp(`value="${SV.paper}" selected`));
  assert.match(html, /Slamtömning · Exempelvägen 12a/);
  editor.shadowRoot.getElementById("entity").fire("change", { target: { value: SV.food } });
  assert.equal(editor.events.at(-1).detail.config.entity, SV.food);
});
