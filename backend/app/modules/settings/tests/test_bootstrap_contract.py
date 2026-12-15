"""The bootstrap contract with the app: `contracts/bootstrap.schema.json` (API_CONVENTIONS §1).

The app validates the response against the same file, so the schema may only grow: a field may be
added, never removed or changed. After an intended change, regenerate it with
`UPDATE_CONTRACTS=1 uv run pytest app/modules/settings/tests/test_bootstrap_contract.py` and commit
the file with the change.
"""

import json
import os
from pathlib import Path
from typing import Any

import httpx

from app.modules.access.tests.factories import AccessRecords
from app.modules.settings.schemas.bootstrap import BootstrapRead
from app.modules.settings.tests.test_bootstrap_api import as_user, bootstrap

CONTRACT = Path(__file__).resolve().parents[5] / "contracts" / "bootstrap.schema.json"


def current_schema() -> dict[str, Any]:
    schema = BootstrapRead.model_json_schema(mode="serialization")
    schema["$schema"] = "https://json-schema.org/draft/2020-12/schema"
    return schema


def test_the_schema_matches_the_contract() -> None:
    schema = current_schema()
    if os.environ.get("UPDATE_CONTRACTS") == "1":
        CONTRACT.parent.mkdir(exist_ok=True)
        CONTRACT.write_text(json.dumps(schema, indent=2, ensure_ascii=False) + "\n")
    stored = json.loads(CONTRACT.read_text())
    assert schema == stored, "The bootstrap shape changed; see this module's docstring."


def _properties(schema: dict[str, Any], name: str) -> set[str]:
    definition = schema if name == "BootstrapRead" else schema["$defs"][name]
    return set(definition["properties"])


async def test_a_response_carries_exactly_the_contracts_fields(
    client: httpx.AsyncClient, org_a: AccessRecords
) -> None:
    body = await bootstrap(client, as_user(org_a.user_id))
    BootstrapRead.model_validate(body)
    schema = json.loads(CONTRACT.read_text())
    assert set(body) == _properties(schema, "BootstrapRead")
    assert set(schema["required"]) == set(body)
    assert set(body["user"]) == _properties(schema, "MeRead")
    assert set(body["organizations"][0]) == _properties(schema, "OrganizationSummary")
    assert set(body["branding"]) == _properties(schema, "BrandingRead")
