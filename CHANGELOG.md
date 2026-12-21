# Changelog

## 2.2.0

### New

- **Choose how many days ahead to be reminded**, from 0 to 14, in the options of the integration. The new binary sensor **Pickup soon** is on from that many days before a pickup through the day itself, and the reminder on the card starts then too. It is 1 day unless you change it, so the card reminds you the day before, like it did. **Pickup today** and **Pickup tomorrow** stay the same.

### Changed

- The settings of the two cards are now a standard Home Assistant form. Cards you already have keep their settings. Instead of ticking the containers to show, you pick the ones to hide.
- The card picker shows the names of the cards in your language.

## 2.1.1

### Fixed

- The cards often showed "Configuration error" when a dashboard was opened, because they were loaded before Home Assistant had started. They now wait for it.

## 2.1.0

### Find the right address

Setup no longer adds an address you haven't seen. After the search, the last step shows the address SRV found, its customer number, and what SRV empties there with the next dates. Choose **Yes, use this address**, or **No, search again**. The list of addresses has **None of these, search again** too. Changing the address with **Reconfigure** works the same way.

SRV's search only suggests a few loose matches, and otherwise answers with its single best guess. Before, typing part of a street could set up a different address without asking.

### Also

- When none of SRV's suggestions matches the street you typed, SRV's best guess is added to the list.
- A town after a comma, like `Storgatan 1A, Handen`, narrows the list.
- An address that several properties share lists them by customer number, instead of only asking for yours.

## 2.0.0

A new SRV återvinning integration, written from scratch. It reads the same schedule as [När hämtar vi ditt avfall?](https://www.srvatervinning.se/avfallshamtning/nar-hamtar-vi-ditt-avfall) on srvatervinning.se, for every address SRV collects from in Botkyrka, Haninge, Huddinge, Nynäshamn, and Salem.

Needs Home Assistant 2026.11 or newer.

### What's new

- **Set up in the UI.** Search for your address, or use your customer number. No more YAML. You can change the address later with **Reconfigure**.
- **A device for each address**, with a sensor for the next pickup and one for each container. There are also binary sensors for *pickup today* and *pickup tomorrow*, a calendar of every pickup, and an event when SRV changes the schedule.
- **Every kind of container is known:** bins, the two-compartment bins and the metal box of Sortera hemma, four-compartment bins, garden waste, sacks, septic tanks, closed tanks, small treatment plants, phosphorus traps, grease traps, and latrine.
- **Two dashboard cards**, with a drawing of each container. Home Assistant loads them by itself, so you don't need to add a dashboard resource.
- **English and Swedish** throughout.
- **Its own icon** in Home Assistant, from the integration's `brand` folder.
- **Diagnostics**, and a repair that asks you to check the address when SRV lists nothing there twice in a row.

### Upgrading from 1.0

The integration has a new domain, `srv_atervinning` (it was `srv`), so it can't update in place.

1. Remove the `platform: srv` sensors from `configuration.yaml`.
2. In the Marketplace, remove **SRV återvinning** and restart Home Assistant.
3. Download it again, restart, and add **SRV återvinning** under **Settings** > **Devices & services**.

See the [README](https://github.com/mattsfalco/srv-atervinning#readme) for everything else.

## 1.0.1

Ordered correctly for validation checks.

## 1.0.0
Initial release.
