"""Constants for the SRV återvinning integration."""

from __future__ import annotations

from datetime import timedelta
import logging
from typing import Final

DOMAIN: Final = "srv_atervinning"
# Same as in manifest.json and the card, which a test checks.
VERSION: Final = "2.1.1"
LOGGER = logging.getLogger(__package__)

BASE_URL: Final = "https://www.srvatervinning.se"
SCHEDULE_URL: Final = f"{BASE_URL}/avfallshamtning/nar-hamtar-vi-ditt-avfall"

CONF_QUERY: Final = "query"
CONF_CUSTOMER_ID: Final = "customer_id"
CONF_STREET: Final = "street"
CONF_ZIP_CODE: Final = "zip_code"
CONF_CITY: Final = "city"
CONF_PICTURES: Final = "pictures"
CONF_ADVANCE_DAYS: Final = "advance_days"
CONF_SELECTION: Final = "selection"

DEFAULT_PICTURES: Final = True
# How many days before a pickup the reminder starts. 0 is on the day itself.
DEFAULT_ADVANCE_DAYS: Final = 1
MAX_ADVANCE_DAYS: Final = 14

# SRV updates its schedule database once a day, at 06:00. Asking four times a
# day picks up a change the same morning, and goes easy on the site.
UPDATE_INTERVAL: Final = timedelta(hours=6)

# How many upcoming pickups the sensors list for the card. A year of weekly
# pickups fits, and the list is left out of the recorder.
MAX_LISTED_PICKUPS: Final = 60

# Where the card and the container pictures are served.
URL_BASE: Final = f"/{DOMAIN}"
CARD_FILENAME: Final = "srv-atervinning-card.js"
IMAGES_URL: Final = f"{URL_BASE}/images"
