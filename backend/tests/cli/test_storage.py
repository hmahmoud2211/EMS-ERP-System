"""`create-bucket`: the private bucket files are kept in (D-092)."""

import uuid
from dataclasses import replace

import pytest

from app.cli.inputs import CliError
from app.cli.runtime import Runtime
from app.cli.storage import create_bucket
from app.integrations.object_storage import ObjectStorage
from tests.cli.conftest import given


async def test_creates_the_bucket_once(runtime: Runtime) -> None:
    bucket = f"ems-erp-test-cli-{uuid.uuid7().hex[-12:]}"
    settings = runtime.settings.model_copy(update={"storage_bucket": bucket})
    storage = ObjectStorage(settings)
    try:
        created = await create_bucket(replace(runtime, settings=settings), given())
        again = await create_bucket(replace(runtime, settings=settings), given())
        await storage.check()
    finally:
        await storage._call(lambda client: client.delete_bucket(Bucket=bucket))
    assert created == f"Created the bucket {bucket}."
    assert again == f"The bucket {bucket} exists already. Its rules are up to date."


async def test_says_when_storage_cannot_be_used(runtime: Runtime) -> None:
    settings = runtime.settings.model_copy(update={"storage_endpoint_url": "http://localhost:9"})
    with pytest.raises(CliError, match=r"^Object storage can't be used: EndpointConnectionError"):
        await create_bucket(replace(runtime, settings=settings), given())
