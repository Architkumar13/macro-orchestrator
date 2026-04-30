from collections.abc import AsyncIterator
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest
from _pytest.monkeypatch import MonkeyPatch

from app.routes.sync import _drive


class _FakeGraph:
    def __init__(self, events: list[tuple[str, Any]]) -> None:
        self._events = events

    async def astream(
        self, initial: dict[str, Any], config: dict[str, Any], stream_mode: list[str]
    ) -> AsyncIterator[tuple[str, Any]]:
        for ev in self._events:
            yield ev


@pytest.mark.asyncio
async def test_drive_emits_cooking_state_per_cook_or_order_node(
    monkeypatch: MonkeyPatch,
) -> None:
    published: list[dict[str, Any]] = []
    bus = MagicMock()
    bus.publish = AsyncMock(side_effect=lambda rid, msg: published.append(msg))
    monkeypatch.setattr("app.routes.sync.sse_bus", bus)
    runs = MagicMock()
    runs.set_status = AsyncMock()
    monkeypatch.setattr("app.routes.sync.runs_repo", lambda: runs)

    graph = _FakeGraph([
        ("updates", {"vision": {}}),
        ("updates", {"recipe_generator": {}}),
        ("updates", {"restaurant_finder": {}}),
        ("updates", {"assembler": {}}),
    ])
    await _drive(graph=graph, run_id="r1", initial={"graph_type": "cook_or_order"})

    cooking = [m for m in published if m.get("type") == "cooking_state"]
    assert [m["label"] for m in cooking] == [
        "Tasting the picture",
        "Cooking up options",
        "Cooking up options",
        "Plating up",
    ]
    assert any(m.get("type") == "ready" for m in published)
    assert not any(m.get("type") == "done" for m in published)


@pytest.mark.asyncio
async def test_drive_emits_done_for_daily_sync(monkeypatch: MonkeyPatch) -> None:
    published: list[dict[str, Any]] = []
    bus = MagicMock()
    bus.publish = AsyncMock(side_effect=lambda rid, msg: published.append(msg))
    monkeypatch.setattr("app.routes.sync.sse_bus", bus)
    runs = MagicMock()
    runs.set_status = AsyncMock()
    monkeypatch.setattr("app.routes.sync.runs_repo", lambda: runs)

    graph = _FakeGraph([
        ("updates", {"assessor": {}}),
        ("updates", {"fetcher": {}}),
    ])
    await _drive(graph=graph, run_id="r1", initial={"graph_type": "daily_sync"})

    assert any(m.get("type") == "done" for m in published)
    assert not any(m.get("type") == "ready" for m in published)


@pytest.mark.asyncio
async def test_drive_skips_unknown_nodes_in_cooking_mapping(
    monkeypatch: MonkeyPatch,
) -> None:
    """Nodes not in _COOKING_STATE_BY_NODE (e.g. an unrecognised intermediate
    node) should still produce a 'node' event but no 'cooking_state'."""
    published: list[dict[str, Any]] = []
    bus = MagicMock()
    bus.publish = AsyncMock(side_effect=lambda rid, msg: published.append(msg))
    monkeypatch.setattr("app.routes.sync.sse_bus", bus)
    runs = MagicMock()
    runs.set_status = AsyncMock()
    monkeypatch.setattr("app.routes.sync.runs_repo", lambda: runs)

    graph = _FakeGraph([("updates", {"unknown_node": {}})])
    await _drive(graph=graph, run_id="r1", initial={"graph_type": "daily_sync"})

    assert any(
        m.get("type") == "node" and m.get("node") == "unknown_node"
        for m in published
    )
    assert not any(m.get("type") == "cooking_state" for m in published)
