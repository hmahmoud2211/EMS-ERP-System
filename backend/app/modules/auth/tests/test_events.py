"""Login-history helpers: identifier masking and the client description."""

import pytest
from starlette.requests import Request

from app.modules.auth.enums import ClientPlatform
from app.modules.auth.services.events import ClientInfo, mask_identifier
from app.modules.auth.services.sessions import ip_network


@pytest.mark.parametrize(
    ("identifier", "masked"),
    [
        ("someone@example.test", "s***@example.test"),
        ("SYN-E0042", "S***2"),
        ("AB", "***"),
    ],
)
def test_masks_identifiers(identifier: str, masked: str) -> None:
    assert mask_identifier(identifier) == masked


def _request(host: str | None, headers: dict[str, str]) -> Request:
    raw = [(name.lower().encode(), value.encode()) for name, value in headers.items()]
    client = (host, 1234) if host is not None else None
    return Request({"type": "http", "headers": raw, "client": client})


def test_describes_the_client() -> None:
    info = ClientInfo.of(
        _request(
            "192.0.2.10",
            {"X-Client-Platform": "IOS", "X-Client-Version": "1.2.3", "User-Agent": "U" * 400},
        )
    )
    assert info == ClientInfo("192.0.2.10", "U" * 300, ClientPlatform.IOS, "1.2.3")


def test_ignores_unknown_platforms_and_addresses() -> None:
    info = ClientInfo.of(_request("testclient", {"X-Client-Platform": "windows"}))
    assert (info.ip_address, info.platform, info.app_version) == (None, None, None)


@pytest.mark.parametrize(
    ("address", "network"),
    [
        ("192.0.2.10", "192.0.2.0/24"),
        ("2001:db8:1234:5678::1", "2001:db8:1234::/48"),
        (None, None),
    ],
)
def test_shows_only_the_network_of_an_address(address: str | None, network: str | None) -> None:
    assert ip_network(address) == network
