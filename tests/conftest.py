from pathlib import Path

import pytest

from tests.support import free_port


@pytest.fixture
def config(tmp_path, monkeypatch):
    monkeypatch.delenv("DESK_EDITION", raising=False)
    card = tmp_path / "card.json"
    card.write_bytes(Path("examples/card.json").read_bytes())
    registry = tmp_path / "identities.json"
    monkeypatch.setenv("DESK_STATE", str(tmp_path))
    monkeypatch.setenv("DESK_STUDIO", "a")
    monkeypatch.setenv("DESK_CATALOG", str(card))
    monkeypatch.setenv("DESK_IDENTITIES", str(registry))
    monkeypatch.setenv("DESK_PARTNER", f"http://127.0.0.1:{free_port()}")
    monkeypatch.setenv("DESK_HTTP_PORT", str(free_port()))
    return tmp_path
