import hashlib
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.domain.types import IngredientItem
from app.graphs.nodes.ingredient_extractor import IngredientExtractor


@pytest.mark.asyncio
async def test_extractor_calls_llm_and_records_sha() -> None:
    llm = MagicMock()
    llm.extract_ingredients = AsyncMock(return_value=[
        IngredientItem(name="chicken breast", qty_text="500g", confidence=0.9),
        IngredientItem(name="lettuce", qty_text="1 head", confidence=0.85),
    ])
    runs_repo = MagicMock()
    runs_repo.snapshot = AsyncMock()

    node = IngredientExtractor(llm=llm, runs_repo=runs_repo)
    image = b"fake-jpeg-bytes"
    out = await node({
        "user_id": "u1", "run_id": "r1", "graph_type": "image_to_cart",
        "image_bytes": image,
    })
    assert out["image_sha256"] == hashlib.sha256(image).hexdigest()
    assert len(out["extracted_ingredients"]) == 2
    assert "image_bytes" not in out
    runs_repo.snapshot.assert_awaited_once()
    snap_kwargs = runs_repo.snapshot.await_args.kwargs
    assert snap_kwargs["node"] == "IngredientExtractor"
    assert snap_kwargs["state"]["image_sha256"] == out["image_sha256"]
    assert len(snap_kwargs["state"]["ingredients"]) == 2
    snap_args = runs_repo.snapshot.await_args.args
    assert snap_args[0] == "r1"


@pytest.mark.asyncio
async def test_extractor_errors_on_empty_result() -> None:
    llm = MagicMock()
    llm.extract_ingredients = AsyncMock(return_value=[])
    runs_repo = MagicMock()
    runs_repo.snapshot = AsyncMock()
    node = IngredientExtractor(llm=llm, runs_repo=runs_repo)
    out = await node({
        "user_id": "u1", "run_id": "r1", "graph_type": "image_to_cart",
        "image_bytes": b"x",
    })
    assert out["error"] == "no_ingredients_extracted"
    runs_repo.snapshot.assert_not_awaited()
