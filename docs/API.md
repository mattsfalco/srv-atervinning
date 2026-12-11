# How srvatervinning.se tells when it collects

The page [När hämtar vi ditt avfall?](https://www.srvatervinning.se/avfallshamtning/nar-hamtar-vi-ditt-avfall)
on srvatervinning.se reads three JSON endpoints, without signing in. The
integration reads the same ones, the way the page does. They are not a public
API: SRV can change them at any time, and this is what they looked like in
December 2026.

All three are `GET` requests under:

```
https://www.srvatervinning.se/rest-api/core/sewagePickup/
```

## getSuggestions

What the search box suggests while you type.

```
getSuggestions?query=Exempelvägen 12a
```

```json
{
  "results": [
    {
      "name": "Exempelvägen 12a, 13799 EXEMPELBY",
      "customerId": "100001",
      "address": "Exempelvägen 12a",
      "city": "EXEMPELBY"
    }
  ]
}
```

- It gives a few loose matches, not every address that fits: mostly one to
  four, and they don't always start with what was typed. The page asks for
  them once more than three letters are typed.
- `Exempelvägen 12 A` finds nothing: house letters are written together with
  the number, in lower case. A comma and a city also find nothing, so the
  integration splits those off.
- Every property has its own customer number, so the same address can come
  back more than once.

## search

The containers of an address, or every address of a customer number.

```
search?query=Exempelvägen 12a&city=
search?query=100001&city=
```

```json
{
  "multipleAddresses": false,
  "customerAddresses": [
    {"address": "Exempelvägen 12a", "zip": "13799", "city": "EXEMPELBY", "merged": "Exempelvägen 12a, 13799 EXEMPELBY"}
  ],
  "results": [
    {
      "customerId": "100001",
      "address": "Exempelvägen 12a",
      "zipCode": "13799",
      "city": "EXEMPELBY",
      "containers": [ ... ]
    }
  ],
  "itemsPerPage": 10
}
```

- For a street, `results` holds one address: the best guess of SRV, also when
  the street is only partly typed or has another number. This is what the page
  shows when you press Enter.
- `customerAddresses` is only filled in for a search by customer number.
- When more than one property has the address, the answer is
  `422 Unprocessable Entity` with `{"status": "Identical addresses"}`. Only a
  search by customer number gets past it.

## searchByCustomerAndAddress

The containers of one property, with their schedules. This is what the
integration reads every six hours.

```
searchByCustomerAndAddress?address=Exempelvägen 12a&zipCode=13799&city=EXEMPELBY&customerId=100001
```

```json
{
  "containers": [
    {
      "containerId": "1000001002",
      "customerId": "100001",
      "address": "Exempelvägen 12a",
      "zipCode": "13799",
      "city": "EXEMPELBY",
      "propertyCode": "EXEMPEL 1:23",
      "contentType": "Slamtömning",
      "containerType": "Tank 5 kbm",
      "frequency": false,
      "hasFrequency": false,
      "firstCalendarDate": "2027-01-04",
      "calendars": [
        {
          "id": 1000002005.0,
          "startDate": "2027-01-04",
          "endDate": "2027-01-11",
          "validDays": 7,
          "weeks": "v. 1 2027",
          "dayName": "Måndag",
          "startDateHuman": "Måndag 4 januari 2027",
          "jobTemplate": "Avtalad tid för slamtömning",
          "isActive": true,
          "isExtraPickup": false
        }
      ]
    }
  ],
  "itemsPerPage": 10
}
```

What the fields mean:

| Field | Meaning |
| --- | --- |
| `contentType` | What is in the container: `Matavfall`, `Restavfall`, `Papper och Plast`, `Slamtömning`, `Kärl 1`, and so on |
| `containerType` | The container, with its size: `Kärl 140 liter brunt`, `Kärl 370 liter två fack`, `Tank 5 kbm`, `Slamavskiljare 1 kbm` |
| `frequency` | How often it is emptied, like `Varje år`. `false` when there is none; `hasFrequency` says the same |
| `calendars` | About a year of dates |
| `startDate` | The day of the pickup, or the first day of a window |
| `endDate` | The day after the window, or `null` for a single day |
| `validDays` | How many days the pickup can take place on: 1 for a bin, 7 to 28 for sludge |
| `weeks` | The week of a window, like `v. 33 2027` |
| `jobTemplate` | The job: `Tömning`, `Tömning FNI Enbo`, `Avtalad tid för slamtömning`, `Sambandstömning`, `Utleverans` (a bin is delivered), `Hemtagning` (a bin is taken back) |
| `isActive` | `false` for a pickup that was called off |
| `isExtraPickup` | An emptying that was ordered on top of the schedule |

Sludge is not emptied on one set day, but some day in a window of one to four
weeks. The integration keeps that window: the calendar has one event over all
its days, and the sensor shows the first day, with `last_day` in its
attributes.
