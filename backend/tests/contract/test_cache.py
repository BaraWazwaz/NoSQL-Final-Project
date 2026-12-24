from __future__ import annotations

import time


def test_set_get_delete(cache, uid):
    k = f"t:{uid}:a"
    assert cache.get(k) is None
    cache.set(k, {"x": [1, 2, {"y": "ع"}]}, 60)
    assert cache.get(k) == {"x": [1, 2, {"y": "ع"}]}
    assert cache.delete(k, f"t:{uid}:missing") == 1
    assert cache.get(k) is None


def test_ttl_expires(cache, uid):
    cache.set(f"t:{uid}:ttl", "v", 1)
    assert cache.get(f"t:{uid}:ttl") == "v"
    time.sleep(1.2)
    assert cache.get(f"t:{uid}:ttl") is None


def test_prefix_operations(cache, uid):
    for i in range(3):
        cache.set(f"p:{uid}:{i}", i, 60)
    cache.set(f"q:{uid}:0", 0, 60)
    assert cache.keys(f"p:{uid}:") == [f"p:{uid}:{i}" for i in range(3)]
    assert cache.delete_prefix(f"p:{uid}:") == 3
    assert cache.keys(f"p:{uid}:") == [] and cache.get(f"q:{uid}:0") == 0
    cache.delete(f"q:{uid}:0")


def test_get_or_set(cache, uid):
    calls = []
    factory = lambda: calls.append(1) or {"v": 1}  # noqa: E731
    assert cache.get_or_set(f"g:{uid}", factory, 60) == ({"v": 1}, False)
    assert cache.get_or_set(f"g:{uid}", factory, 60) == ({"v": 1}, True)
    assert len(calls) == 1
    cache.delete(f"g:{uid}")
