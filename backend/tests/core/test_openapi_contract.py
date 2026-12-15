"""The API contract with the app: `contracts/openapi.json` (API_CONVENTIONS §16).

The app's TypeScript types are generated from this file, so it must match the code. After an
intended change to the API, regenerate it with
`UPDATE_CONTRACTS=1 uv run pytest tests/core/test_openapi_contract.py`, then the types with
`npm run api:types` in `mobile/`, and commit both with the change.
"""

import json
import os
from pathlib import Path
from typing import Any

from app.core.config import Environment, Settings
from app.main import create_app

CONTRACT = Path(__file__).resolve().parents[3] / "contracts" / "openapi.json"


def current_document(settings: Settings) -> dict[str, Any]:
    document: dict[str, Any] = create_app(settings, configure_logging=False).openapi()
    # Round-trip through JSON so the comparison sees what the file can hold.
    parsed: dict[str, Any] = json.loads(json.dumps(document))
    return parsed


def test_the_document_matches_the_contract(settings: Settings) -> None:
    document = current_document(settings)
    if os.environ.get("UPDATE_CONTRACTS") == "1":
        CONTRACT.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n")
    stored = json.loads(CONTRACT.read_text())
    assert document == stored, "The API changed; see this module's docstring."


def test_the_document_does_not_depend_on_the_environment(settings: Settings) -> None:
    production = settings.model_copy(update={"app_environment": Environment.PRODUCTION})
    assert current_document(production) == current_document(settings)
