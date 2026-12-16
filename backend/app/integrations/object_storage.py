"""Private S3-compatible object storage: MinIO in development (ARCHITECTURE §14, D-092).

The API never carries a file's bytes to or from the app. It hands out presigned URLs that last five
minutes (SECURITY §11): an upload URL is signed for one key, content type, and size, so storage
itself refuses anything else, and a download URL always answers with `attachment`.

boto3 is synchronous, so every call that reaches storage runs in a thread. Presigning only computes
a signature. Storage problems surface as `StorageUnavailableError`, without the URL or the key.
"""

import asyncio
import shutil
from collections.abc import Callable
from contextlib import closing
from functools import cached_property
from typing import IO, TYPE_CHECKING, Any, Final
from urllib.parse import quote

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from app.core.config import Settings

if TYPE_CHECKING:
    from types_boto3_s3.client import S3Client
    from types_boto3_s3.type_defs import LifecycleRuleTypeDef

URL_SECONDS: Final = 300
_CHUNK: Final = 1024 * 1024
_MISSING: Final = frozenset({"404", "NoSuchKey", "NotFound", "NoSuchBucket"})
QUARANTINE: Final = "quarantine/"
# An upload URL still works for a few minutes after its file was inspected. Nothing reads what it
# brings then, and storage itself clears it away.
_QUARANTINE_RULE: Final[LifecycleRuleTypeDef] = {
    "ID": "expire-quarantine",
    "Status": "Enabled",
    "Filter": {"Prefix": QUARANTINE},
    "Expiration": {"Days": 1},
}


class StorageUnavailableError(Exception):
    """Storage isn't configured, can't be reached, or refused the call."""


class ObjectStorage:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self.bucket = settings.storage_bucket

    def _client(self, endpoint: str) -> S3Client:
        credentials = self._settings.storage_credentials
        if credentials is None:
            msg = "STORAGE_ACCESS_KEY_ID and STORAGE_SECRET_ACCESS_KEY are not set"
            raise StorageUnavailableError(msg)
        key, secret = credentials
        timeout = self._settings.storage_timeout_seconds
        client: S3Client = boto3.client(
            "s3",
            endpoint_url=endpoint,
            region_name=self._settings.storage_region,
            aws_access_key_id=key,
            aws_secret_access_key=secret,
            config=Config(
                signature_version="s3v4",
                s3={"addressing_style": "path"},
                connect_timeout=timeout,
                read_timeout=timeout,
                retries={"total_max_attempts": 2, "mode": "standard"},
                # Not every S3-compatible server knows the newer default checksums, and a presigned
                # upload must not demand one from the app.
                request_checksum_calculation="when_required",
                response_checksum_validation="when_required",
            ),
        )
        return client

    @cached_property
    def _internal(self) -> S3Client:
        return self._client(self._settings.storage_endpoint_url)

    @cached_property
    def _public(self) -> S3Client:
        """Signs the URLs the app uses, which name the host it reaches storage at."""
        return self._client(self._settings.storage_public_url)

    async def _call[ResultT](self, work: Callable[[S3Client], ResultT]) -> ResultT:
        try:
            return await asyncio.to_thread(lambda: work(self._internal))
        except (BotoCoreError, ClientError) as error:
            raise StorageUnavailableError(_reason(error)) from None

    def upload_url(self, key: str, content_type: str, size_bytes: int) -> str:
        """For one PUT of exactly this type and size; `Content-Type` must be sent as signed."""
        return self._public.generate_presigned_url(
            "put_object",
            Params={
                "Bucket": self.bucket,
                "Key": key,
                "ContentType": content_type,
                "ContentLength": size_bytes,
            },
            ExpiresIn=URL_SECONDS,
        )

    def download_url(self, key: str, file_name: str, content_type: str) -> str:
        """Always a download, never shown inline, and kept by no cache on the way or on the device
        (SECURITY §11)."""
        return self._public.generate_presigned_url(
            "get_object",
            Params={
                "Bucket": self.bucket,
                "Key": key,
                "ResponseContentDisposition": content_disposition(file_name),
                "ResponseContentType": content_type,
                "ResponseCacheControl": "private, no-store",
            },
            ExpiresIn=URL_SECONDS,
        )

    async def size(self, key: str) -> int | None:
        """The object's size, or None when there is no such object."""

        def head(client: S3Client) -> int | None:
            try:
                return client.head_object(Bucket=self.bucket, Key=key)["ContentLength"]
            except ClientError as error:
                if _code(error) in _MISSING:
                    return None
                raise

        return await self._call(head)

    async def read(self, key: str, into: IO[bytes]) -> None:
        def copy(client: S3Client) -> None:
            with closing(client.get_object(Bucket=self.bucket, Key=key)["Body"]) as body:
                shutil.copyfileobj(body, into, _CHUNK)

        await self._call(copy)

    async def write(self, key: str, content: IO[bytes], content_type: str) -> None:
        await self._call(
            lambda client: client.put_object(
                Bucket=self.bucket, Key=key, Body=content, ContentType=content_type
            )
        )

    async def delete(self, *keys: str) -> None:
        """Deleting an object that isn't there succeeds."""

        def remove(client: S3Client) -> None:
            for key in keys:
                client.delete_object(Bucket=self.bucket, Key=key)

        await self._call(remove)

    async def check(self) -> None:
        """Raises unless the bucket can be reached."""
        await self._call(lambda client: client.head_bucket(Bucket=self.bucket))

    async def create_bucket(self) -> bool:
        """Creates the private bucket, if there is none yet, and has it drop what stays in the
        quarantine for a day. Returns whether it was created."""

        def create(client: S3Client) -> bool:
            try:
                client.head_bucket(Bucket=self.bucket)
                created = False
            except ClientError as error:
                if _code(error) not in _MISSING:
                    raise
                client.create_bucket(Bucket=self.bucket)
                created = True
            client.put_bucket_lifecycle_configuration(
                Bucket=self.bucket, LifecycleConfiguration={"Rules": [_QUARANTINE_RULE]}
            )
            return created

        return await self._call(create)


def content_disposition(file_name: str) -> str:
    """`attachment` with the name in ASCII for old clients, and in full (RFC 6266)."""
    plain = "".join(
        char if char.isascii() and char.isprintable() and char not in '"\\%' else "_"
        for char in file_name
    )
    return f"attachment; filename=\"{plain}\"; filename*=UTF-8''{quote(file_name, safe='')}"


def _code(error: ClientError) -> str:
    details: dict[str, Any] = dict(error.response.get("Error", {}))
    return str(details.get("Code", ""))


def _reason(error: BotoCoreError | ClientError) -> str:
    """The kind of failure only: botocore's messages name the URL and the key."""
    return _code(error) if isinstance(error, ClientError) else type(error).__name__
