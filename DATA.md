# Data sources

Where the sample data comes from, what is made up, and why. The data lives in `backend/app/seed/` (`sample_data.py` holds the facts, the other files turn them into documents) and is loaded by `./scripts/seed.sh`.

## From public sources

**Sites (11)** are real places. Their heritage status was checked against:

* UNESCO, State of Palestine: <https://whc.unesco.org/en/statesparties/ps>
  * World Heritage: Birthplace of Jesus, Church of the Nativity and the Pilgrimage Route (2012); Palestine: Land of Olives and Vines, Battir (2014); Hebron/Al-Khalil Old Town (2017), which holds the Ibrahimi Mosque; Ancient Jericho/Tell es-Sultan (2023); Sebastia (2026).
  * Tentative List: Hisham's Palace/Khirbet al-Mafjar, Jabal al-Fureidis/Herodium, The Historic City of Nablus.
* Ministry of Tourism and Antiquities, page for Sebastia: <https://www.travelpalestine.ps/en/Site/59>

Two exceptions are stated in `SOURCES` in `sample_data.py`:

* The Old City of Jerusalem is on the UNESCO list under Jordan's nomination (1981), not Palestine's.
* The Palestinian Museum (Birzeit) and the church of Burqin have no list entry. Their descriptions come from general knowledge and should be checked before a demo.

The descriptions are written in our own words, in Arabic and English, not copied from those pages. Coordinates are approximate, and the nearby places of each site were picked by hand.

## Made up, with the basis

There is no official source for any of the following, and inventing real businesses with real contact details would be wrong, so all of it is fictional and uses `example` addresses and `555` numbers.

| Data | Count | Basis |
|---|---|---|
| Guesthouses and rooms | 4 guesthouses | Placed in real cities (Beit Sahour, Nablus, Jericho, Jerusalem). Room types, prices and capacities follow what small guesthouses typically offer. |
| Guides | 4 | Each is given the sites they "know". Their languages and bios fit those sites. |
| Visitors | 8 | Mixed Arabic and English names and interests, so recommendations and both languages can be tried. |
| Tours | 8 tours on 27 dates | Each is tied to one or more real sites, with a start, length, capacity and price that suit the site. Dates are relative to the day of seeding: some past (completed), one running, some coming. |
| Bookings | about 126 | Three to six visitors per tour, so tours are partly full. Status follows the tour: past ones are attended (now and then the last visitor cancelled), the running one registers its first visitor, coming ones are paid. Booking dates fall 2 to 30 days before the tour. A handful of past guesthouse stays are added. |
| Reviews | about 124 | Only attended bookings are reviewed (about three in four of them). The rating is drawn with weights (5 stars 45%, 4 stars 30%, 3 stars 12%, 2 stars 9%, 1 star 4%), so most reviews are positive. The text comes from a small hand-written set of positive, neutral and negative sentences in Arabic and English that matches the rating. The sentiment score is then computed from the text. |
| Analytics events | about 80,000 | See below. |
| Pictures | 10 | Illustrations drawn with a script, not photographs and not taken from anywhere. Three for each site, guesthouse and tour, two for each room, picked by a hash of the listing's id so every run gives the same ones. There are no profile pictures. |

### Why the analytics are generated

A real history of views would need a live site. To have enough points to try the time-series queries (by month, weekday and season), each listing gets between 300 and 3,000 views spread over the past year, and every other kind is a fixed share of its views: bookings 1 in 15, attendances 1 in 20, positive reviews 1 in 40, negative reviews 1 in 150. Timestamps are random within the past 360 days. The bookings, attendances and reviews of the documents above also write their own events, so the totals include them.

### Repeatable

The random generator is seeded (`rng_seed=7`), so the same data comes out every time. Only the dates move, because they are counted from the day of seeding.
