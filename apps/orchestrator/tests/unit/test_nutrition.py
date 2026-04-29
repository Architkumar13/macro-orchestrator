from unittest.mock import AsyncMock, MagicMock

import pytest
from mongomock_motor import AsyncMongoMockClient

from app.db.repos.nutrition_cache_repo import NutritionCacheRepo
from app.integrations.nutrition import NutritionEstimator


@pytest.mark.asyncio
async def test_estimator_uses_cache_on_repeat() -> None:
    db = AsyncMongoMockClient()["test"]
    cache = NutritionCacheRepo(db)
    llm = MagicMock()
    llm.chat_json = AsyncMock(
        return_value={
            "protein_g": 30,
            "calories": 580,
            "carbs_g": 60,
            "fat_g": 18,
        }
    )
    estimator = NutritionEstimator(llm=llm, cache=cache)

    first = await estimator.estimate("chicken biryani 1 plate (500g)")
    second = await estimator.estimate("chicken biryani 1 plate (500g)")
    assert first.protein_g == 30
    assert second.protein_g == 30
    assert llm.chat_json.await_count == 1


@pytest.mark.asyncio
async def test_estimator_validates_schema_and_clamps_negatives() -> None:
    db = AsyncMongoMockClient()["test"]
    cache = NutritionCacheRepo(db)
    llm = MagicMock()
    llm.chat_json = AsyncMock(
        return_value={
            "protein_g": -5,
            "calories": 200,
            "carbs_g": 10,
            "fat_g": 5,
        }
    )
    estimator = NutritionEstimator(llm=llm, cache=cache)
    result = await estimator.estimate("water")
    assert result.protein_g == 0
    assert result.calories == 200


@pytest.mark.asyncio
async def test_estimator_raises_on_llm_failure() -> None:
    db = AsyncMongoMockClient()["test"]
    cache = NutritionCacheRepo(db)
    llm = MagicMock()
    llm.chat_json = AsyncMock(side_effect=RuntimeError("rate limited"))
    estimator = NutritionEstimator(llm=llm, cache=cache)
    with pytest.raises(RuntimeError):
        await estimator.estimate("salad")


@pytest.mark.asyncio
async def test_estimator_normalises_query_for_cache_key() -> None:
    """Same meaning, different whitespace/casing → one LLM call."""
    db = AsyncMongoMockClient()["test"]
    cache = NutritionCacheRepo(db)
    llm = MagicMock()
    llm.chat_json = AsyncMock(
        return_value={
            "protein_g": 10,
            "calories": 100,
            "carbs_g": 0,
            "fat_g": 0,
        }
    )
    estimator = NutritionEstimator(llm=llm, cache=cache)
    await estimator.estimate("Chicken Biryani  ")
    await estimator.estimate("chicken biryani")
    assert llm.chat_json.await_count == 1
