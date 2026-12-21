# SRV återvinning for Home Assistant

Know when SRV återvinning empties your bins, tanks, and sacks: a calendar, a sensor per container, a reminder the evening before, and a dashboard card with a drawing of every container.

It works for every address that SRV collects from in Botkyrka, Haninge, Huddinge, Nynäshamn, and Salem, and reads the same schedule as [När hämtar vi ditt avfall?](https://www.srvatervinning.se/avfallshamtning/nar-hamtar-vi-ditt-avfall) on srvatervinning.se. Bins, the two-compartment bins and the metal box of Sortera hemma, four-compartment bins, garden waste, sacks, septic tanks, closed tanks, small treatment plants, phosphorus traps, grease traps, and latrine are all known.

This is an unofficial integration. It is not made, endorsed, or supported by SRV återvinning AB. The SRV name belongs to its owner, and is only used to say which collection service this works with. It reads the srvatervinning.se website, so a change to that site can break it.

<img src="https://raw.githubusercontent.com/mattsfalco/srv-atervinning/main/docs/images/card.png" alt="The card in English with a light theme, and in Swedish with a dark theme: a reminder to put out food and residual waste tonight, a tile for each container, the coming pickups, and a month calendar." width="760">

## What you get

Every address becomes a device with these entities:

| Entity | Type | What it shows |
| --- | --- | --- |
| Next pickup | Sensor (date) | The next day anything is emptied, and what |
| Food waste, Residual waste, … | Sensor (date) | One per container: its next emptying, or the first day of a window for sludge |
| Pickup today | Binary sensor | On when something is emptied today |
| Pickup tomorrow | Binary sensor | On the day before: time to put the bins out |
| Pickup soon | Binary sensor | On from the day before a pickup through the day itself. Choose how many days ahead in the [options](#options) |
| Pickups | Calendar | Every pickup as an all-day event, and the days a bin is delivered or taken back |
| Schedule changes | Event | Fires when SRV moves a date, or adds or takes away a container |

The sensors of the containers are named after what they hold:

| English | Swedish | Drawing |
| --- | --- | --- |
| Food waste | Matavfall | Brown, ventilated bin |
| Residual waste | Restavfall | Green bin, with or without a black lid, or a sack |
| Food and residual waste | Mat- och restavfall | Two-compartment bin of Sortera hemma |
| Paper and plastic packaging | Pappers- och plastförpackningar | Two-compartment bin of Sortera hemma |
| Glass and metal packaging | Glas- och metallförpackningar | Bin for clear and coloured glass, with the metal box hung on it |
| Glass packaging | Glasförpackningar | Bin for clear and coloured glass |
| Metal packaging | Metallförpackningar | Metal box |
| Four-compartment bin 1 and 2 | Fyrfackskärl 1 och 2 | Four-compartment bin |
| Garden waste | Trädgårdsavfall | Garden waste bin |
| Sludge emptying | Slamtömning | Septic tank, closed tank, small treatment plant, or phosphorus trap |
| Grease trap | Fettavskiljare | Grease trap |
| Latrine | Latrin | Latrine container |

When an address has two containers of the same kind, like a septic tank and a closed tank, the container is added to the name: **Sludge emptying (Tank 5 kbm)**.

Every container sensor has these attributes, for templates and the card:

| Attribute | Example | What it is |
| --- | --- | --- |
| `days_until` | `2` | Days until the next emptying. 0 on the day, and during a window |
| `content_type` | `Matavfall` | What SRV calls the waste |
| `container_type` | `Kärl 140 liter brunt` | What SRV calls the container |
| `waste` | `food_waste` | The kind of waste, the same in every language |
| `picture` | `bin-brown` | The drawing of the container |
| `volume` | `140 l` | The size of the container, in liters or cubic meters |
| `frequency` | `Varje år` | How often it is emptied, when SRV says |
| `job` | `Tömning` | The job of the next emptying |
| `last_day`, `weeks` | `2027-01-10`, `v. 1 2027` | The last day and the week of a window, for sludge |
| `pickups` | | The coming dates, with what happens on each |

The integration and the card follow the language of Home Assistant, in English and Swedish.

<!-- ha-marketplace:exclude-start -->
## Installation

Needs Home Assistant 2026.11 or newer.

[![Open your Home Assistant instance and open a repository in the Marketplace.](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=mattsfalco&repository=srv-atervinning&category=integration)

1. Select the badge above, and add the repository.
2. Download **SRV återvinning**.

To install it by hand, copy `custom_components/srv_atervinning` to the `custom_components` folder in your Home Assistant configuration folder, and restart Home Assistant.
<!-- ha-marketplace:exclude-end -->

## Set up

[![Open your Home Assistant instance and start setting up a new integration.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=srv_atervinning)

Or go to **Settings** > **Devices & services** > **Add integration**, and search for **SRV återvinning**.

Type your address, or the customer number on your invoice:

| You type | What happens |
| --- | --- |
| `Storgatan 1A` | The address is found, with its postal code |
| `Storgatan 1 A, 136 40 Handen` | The house letter, the postal code, and the town are understood too |
| `Storgatan` | You get the few addresses SRV suggests to pick from, or its best guess |
| `123456` | Every address of the customer number is listed |

Nothing is added before you have seen it: the last step shows the address SRV found, its customer number, and what SRV empties there with the next dates. If it isn't yours, select **No, search again**. The list of addresses has **None of these, search again** too.

SRV only suggests a few addresses, and they don't always start with what you typed, so type the house number when you can. When two properties share an address, the list shows their customer numbers in brackets. If SRV says the address is shared and lists none, use your customer number.

Add the integration again for another address, like a summer house.

To change the address, after a move or when your customer number changes, select **Reconfigure** on the integration. The calendar and the sensors of the address keep their entity IDs, so automations go on working. The containers at the new address get new sensors.

### Options

**Days before a pickup to be reminded**: when **Pickup soon** turns on, and when the reminder on the card starts. 1 by default, the day before, and up to 14. With 0 the reminder is only shown on the day. **Pickup today** and **Pickup tomorrow** stay the same.

**Show pictures of the containers**: the sensors of the containers show their drawing instead of an icon, in the entity list and on any card. On by default.

## Dashboard cards

The integration comes with two cards. Home Assistant loads them by itself, so there is no dashboard resource to add. Edit a dashboard, select **Add card**, and search for **SRV återvinning**.

### The address

A reminder the evening before, a tile per container with its drawing and a countdown, the coming pickups, and a month calendar. Select a container to see its history, and a day in the calendar to see what happens then.

```yaml
type: custom:srv-atervinning-card
device_id: ""          # optional, the first address when empty
title: ""              # optional, the street when empty
show_header: true      # optional
show_banner: true      # optional, the reminder
layout: tiles          # optional: tiles, list, or none
upcoming: 5            # optional, how many coming days to list; 0 hides the list
show_calendar: false   # optional, a month calendar
hide:                  # optional, containers not to show
  - sensor.storgatan_1a_garden_waste
```

The reminder shows the day before a pickup, or [as many days before as you choose](#options), on the day itself, and while a window for sludge is on:

| When | Reminder |
| --- | --- |
| The day before | **Tomorrow: Food waste and Residual waste.** Put the bins out tonight: they should be at the pickup point by 06:00. |
| The day before glass and metal | **Tomorrow: Glass and metal packaging.** Put the bins out tonight: they should be at the pickup point by 06:00. Hang the metal box on the glass bin. |
| The day before a tank is emptied | **Tomorrow: Sludge emptying.** Make sure the lid is free and easy to reach from 06:00 on the first day. |
| On the day | **Today: Food waste and Residual waste.** Before 06:00 it adds: Put the bins out now: they should be at the pickup point by 06:00. |
| Earlier, if you chose more days in the [options](#options) | **In 3 days: Food waste and Residual waste.** Tue, Dec 8 |
| During a window | **This week: Sludge emptying.** Emptied on any day up to and including Sun, Jan 10. |

### One container

A small card for one bin or tank, for a sections dashboard.

```yaml
type: custom:srv-atervinning-bin-card
entity: sensor.storgatan_1a_sludge_emptying
name: ""               # optional, the name of the entity when empty
```

<img src="https://raw.githubusercontent.com/mattsfalco/srv-atervinning/main/docs/images/card-list.png" alt="The card with its containers as a list, during the week a tank is emptied, and two single-container cards." width="760">

### The drawings

Every container type has its own drawing, in the colours of the Swedish sorting signs. They are served by Home Assistant at `/srv_atervinning/images/<picture>.svg`, so you can use them in other cards too, with the `picture` attribute of a sensor.

<img src="https://raw.githubusercontent.com/mattsfalco/srv-atervinning/main/docs/images/containers.png" alt="The twenty drawings: bins for food, residual waste and other waste, a 660 litre container, the bins of Sortera hemma for food and residual waste, plastic and paper, and glass with the metal box hung on it, the glass bin and the metal box on their own, a sack, two four-compartment bins, a garden waste bin, a latrine container, a septic tank, a closed tank, a small treatment plant, a phosphorus trap, and a grease trap." width="760">

## Automations

Put the bins out, the evening before:

```yaml
alias: Put the bins out
triggers:
  - trigger: time
    at: "19:00:00"
conditions:
  - condition: state
    entity_id: binary_sensor.storgatan_1a_pickup_tomorrow
    state: "on"
actions:
  - action: notify.mobile_app_my_phone
    data:
      title: Put the bins out
      message: >
        Tomorrow: {{ state_attr('binary_sensor.storgatan_1a_pickup_tomorrow',
        'content_types') | join(' and ') }}
```

The same, from the calendar. Pickups are all-day events that start at midnight, so an offset of five hours is seven in the evening before:

```yaml
alias: Pickup tomorrow
triggers:
  - trigger: calendar
    event: start
    entity_id: calendar.storgatan_1a_pickups
    offset: "-5:00:00"
actions:
  - action: notify.mobile_app_my_phone
    data:
      message: "Tomorrow: {{ trigger.calendar_event.summary }}"
```

A week before the septic tank is emptied:

```yaml
alias: Septic tank next week
triggers:
  - trigger: template
    value_template: >
      {{ state_attr('sensor.storgatan_1a_sludge_emptying', 'days_until') == 7 }}
actions:
  - action: notify.mobile_app_my_phone
    data:
      message: The septic tank is emptied next week. Make sure the lid is free.
```

When SRV changes the schedule:

```yaml
alias: The schedule changed
triggers:
  - trigger: state
    entity_id: event.storgatan_1a_schedule_changes
    not_from: unavailable
conditions:
  - condition: template
    value_template: "{{ trigger.to_state.state not in ['unavailable', 'unknown'] }}"
actions:
  - action: notify.mobile_app_my_phone
    data:
      message: >
        {% set event = trigger.to_state.attributes %}
        {% if event.event_type == 'schedule_changed' %}
          {{ event.content_type }}: new dates {{ event.added | join(', ') }},
          no longer {{ event.removed | join(', ') }}.
        {% elif event.event_type == 'container_added' %}
          New container: {{ event.content_type }}, {{ event.container_type }}.
        {% else %}
          Container taken away: {{ event.content_type }}, {{ event.container_type }}.
        {% endif %}
```

## Good to know

- SRV asks for the bins to be at the pickup point by 06:00 on the day. **Pickup tomorrow** is on all the day before, for a reminder in the evening.
- Sludge is not emptied on a set day, but on some day within a window of one to four weeks. The sensor shows the first day, and stays on it until the window is over. **Pickup tomorrow** turns on the day before the window starts, and **Pickup soon** stays on until the window is over.
- The schedule is read every six hours. The countdowns move at midnight, without asking SRV again.
- SRV lists about a year of dates, and adds new ones as time goes by. **Schedule changes** only fires for dates that move, not for new dates at the end.
- The days a bin is delivered or taken back are in the calendar, but don't count as an emptying.
- SRV is bringing in Sortera hemma, three bins with two compartments each, step by step until the autumn of 2027. When your bins are swapped, the sensors of the old bins go away, the new bins get sensors of their own, and **Schedule changes** fires for each. Automations that used the old sensors need the new ones. SRV publishes the dates of a new bin within a day of delivering it.
- If SRV lists nothing at the address twice in a row, a repair asks you to check it.
- Your address is only sent to srvatervinning.se. The diagnostics of the integration leave out the address and the customer number.
- How the site works is described in [docs/API.md](https://github.com/mattsfalco/srv-atervinning/blob/main/docs/API.md).

## Updating from version 1

Version 1 was a sensor platform set up in YAML, called `srv`. Version 2 is set up in the user interface, and has a new name, `srv_atervinning`.

1. Remove the `platform: srv` sensors from `configuration.yaml`.
2. Delete the `custom_components/srv` folder, and restart Home Assistant.
3. Install version 2, and set up your address.

The sensors get new entity IDs, so update automations that used the old ones.

## Remove

Remove the integration from **Settings** > **Devices & services**, and then remove it in the Marketplace. If you used the cards, also remove them from your dashboards.

## Development

```sh
python -m pip install -r requirements_test.txt
python -m pytest
node --test tests/card.test.mjs
```

The tests use recorded answers from srvatervinning.se, with an invented address. To check the integration against the site itself, copy `.env.example` to `.env`, which git ignores, put in a real address, and run `python script/live_check.py`. It finds the address like the setup does, lists its containers, and reports a container the integration doesn't know, or a field SRV has added or taken away.

To release a new version, change it in `manifest.json`, `const.py` and the card, write what is new under a heading with the version in [CHANGELOG.md](https://github.com/mattsfalco/srv-atervinning/blob/main/CHANGELOG.md), and merge it to `main`. When the tests and the validation have passed there, the release is published by itself.

The drawings are made by `script/generate_images.py`. Change it, and run it again, rather than editing the SVG files.

If you like the integration, you can [buy me a coffee](https://www.buymeacoffee.com/mattsfalco).
