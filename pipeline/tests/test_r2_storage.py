from collections.abc import Iterator

import boto3
import pytest
from moto import mock_aws

from pipeline.adapters.r2_storage import R2Storage

BUCKET = "test-bucket"


@pytest.fixture
def storage() -> Iterator[R2Storage]:
    with mock_aws():
        client = boto3.client("s3", region_name="us-east-1")
        client.create_bucket(Bucket=BUCKET)
        yield R2Storage(client, bucket=BUCKET)


def _read(storage: R2Storage, key: str) -> str:
    obj = storage._client.get_object(Bucket=BUCKET, Key=key)
    return obj["Body"].read().decode("utf-8")


def test_upload_writes_json(storage: R2Storage) -> None:
    storage.upload("feed.json", '{"articles": []}')

    assert _read(storage, "feed.json") == '{"articles": []}'


def test_upload_overwrites_existing_key(storage: R2Storage) -> None:
    storage.upload("feed.json", '{"articles": [1]}')
    storage.upload("feed.json", '{"articles": [2]}')

    assert _read(storage, "feed.json") == '{"articles": [2]}'


def test_copy_duplicates_object_to_archive_key(storage: R2Storage) -> None:
    storage.upload("feed.json", '{"articles": []}')

    storage.copy("feed.json", "archive/feed-2024-01-01.json")

    assert _read(storage, "feed.json") == '{"articles": []}'
    assert _read(storage, "archive/feed-2024-01-01.json") == '{"articles": []}'
