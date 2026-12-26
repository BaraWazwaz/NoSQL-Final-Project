"""What a document database stores is the entity as JSON; it must come back equal."""

from app.models.entities import GuestHouse, Tour

from .samples import guesthouse, tour


def test_documents_survive_a_dump_and_a_load():
    house, walk = guesthouse(), tour("t1")

    assert GuestHouse.model_validate(house.model_dump(mode="json")) == house
    assert Tour.model_validate(walk.model_dump(mode="json")) == walk
