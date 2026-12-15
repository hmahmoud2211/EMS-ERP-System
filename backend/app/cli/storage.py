"""`create-bucket`: the private bucket files are kept in (D-092).

Run it once per deployment, where the storage service doesn't come with a bucket. A second run only
puts the quarantine rule back in place.
"""

from app.cli.inputs import CliError, Inputs
from app.cli.runtime import Runtime
from app.integrations.object_storage import ObjectStorage, StorageUnavailableError


async def create_bucket(runtime: Runtime, _: Inputs) -> str:
    storage = ObjectStorage(runtime.settings)
    try:
        created = await storage.create_bucket()
    except StorageUnavailableError as error:
        msg = f"Object storage can't be used: {error}."
        raise CliError(msg) from error
    if created:
        return f"Created the bucket {storage.bucket}."
    return f"The bucket {storage.bucket} exists already. Its rules are up to date."
