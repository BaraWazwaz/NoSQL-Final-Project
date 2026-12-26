"""An empty InfluxDB for tests. Uses its own bucket, `metrics_test`, and recreates it every time; the app's bucket is never touched."""

from __future__ import annotations

import json
import os

import pytest

from app.errors import RepositoryUnavailable
from app.repositories.influx_analytics import InfluxAnalyticsRepository

BUCKET = "metrics_test"


def empty_influx_analytics() -> InfluxAnalyticsRepository:
    env = os.environ.get  # the defaults are the values of containers/.env.example
    repo = InfluxAnalyticsRepository(
        env("INFLUXDB_URL", "http://localhost:8086"),
        env("INFLUXDB_TOKEN", "my-super-secret-auth-token"),
        env("INFLUXDB_ORG", "nosql_project"),
        BUCKET,
    )
    try:
        repo.request("GET", "/health")
    except RepositoryUnavailable:
        pytest.skip("InfluxDB is not running: start it with containers/scripts/setup.sh")
    for old in json.loads(repo.request("GET", f"/api/v2/buckets?name={BUCKET}"))["buckets"]:
        repo.request("DELETE", f"/api/v2/buckets/{old['id']}")
    org_id = json.loads(repo.request("GET", f"/api/v2/orgs?org={repo.org}"))["orgs"][0]["id"]
    repo.request(
        "POST", "/api/v2/buckets", json.dumps({"orgID": org_id, "name": BUCKET, "retentionRules": []}).encode()
    )
    return repo
