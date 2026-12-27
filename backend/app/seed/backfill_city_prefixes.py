"""python -m app.seed.backfill_city_prefixes: save every site and guesthouse again so each one gets its `city_prefixes`.
Needed once for documents saved before city search existed; running it again changes nothing."""

from ..config import Settings
from ..repositories.factory import default_repositories

repositories = default_repositories(Settings.from_env())
for places in (repositories.sites, repositories.guesthouses):
    for place in places.list_by_city(None):
        places.insert_or_replace(place)
        print("saved", place.id)
