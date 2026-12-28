"""python -m app.seed.backfill_city_prefixes: save every site and guesthouse again so each one gets its `city_prefixes`.
Needed once for documents saved before city search existed; running it again changes nothing."""

from ..config import Settings
from ..repositories.factory import default_repositories

repositories = default_repositories(Settings.from_env())
for site in repositories.sites.list_by_city(None):
    repositories.sites.insert_or_replace(site)
    print("saved", site.id)
for house in repositories.guesthouses.list_by_city(None):
    repositories.guesthouses.insert_or_replace(house)
    print("saved", house.id)
