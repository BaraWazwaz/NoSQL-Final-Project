"""CacheRepository: a key holds a value for a while; `claim` is the only way to be first."""


def test_a_value_comes_back_until_its_key_is_deleted(cache):
    cache.set("site-page:a", {"x": 1}, 60)
    cache.set("other:b", 2, 60)

    assert cache.get("site-page:a") == {"x": 1}
    assert cache.get("nope") is None

    cache.delete("site-page:a")
    assert cache.get("site-page:a") is None
    assert cache.get("other:b") == 2  # only that key


def test_a_key_is_claimed_by_one_caller_until_it_is_released(cache):
    assert cache.claim("idem:a", 60) is True
    assert cache.claim("idem:a", 60) is False
    assert cache.claim("idem:b", 60) is True

    cache.delete("idem:a")
    assert cache.claim("idem:a", 60) is True
