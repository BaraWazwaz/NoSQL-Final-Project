"""An empty InfluxDB for tests. Uses its own bucket, `metrics_test`, and recreates it every time; the app's bucket is never touched."""
from __future__ import annotations

import os

import pytest

from app.repositories.influx_analytics import InfluxAnalyticsRepository

BUCKET = "metrics_test"


def empty_influx_analytics() -> InfluxAnalyticsRepository:
    env = os.environ.get  # the defaults are the values of containers/.env.example
    repo = InfluxAnalyticsRepository(env("INFLUXDB_URL", "http://localhost:8086"), env("INFLUXDB_TOKEN", "my-super-secret-auth-token"),
                                     env("INFLUXDB_ORG", "nosql_project"), BUCKET)
    if not repo.client.ping():
        pytest.skip("InfluxDB is not running: start it with containers/scripts/start.sh")
    buckets = repo.client.buckets_api()
    if old := buckets.find_bucket_by_name(BUCKET):
        buckets.delete_bucket(old)
    buckets.create_bucket(bucket_name=BUCKET, org=repo.client.org)
    return repo
