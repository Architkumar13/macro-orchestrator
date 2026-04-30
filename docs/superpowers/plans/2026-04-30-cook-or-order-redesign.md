# Cook-or-Order Redesign Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace the existing Image-to-Cart flow with a `cook_or_order` flow that produces three outputs (restaurants, recipes, groceries) from one image upload, simplify the run-page UI on both flows to a 3-state cooking pill, and add a dual cart (Swiggy food + Instamart grocery) to the navbar.

**Architecture:** New LangGraph (`cook_or_order`: vision → parallel(recipe_generator, restaurant_finder) → assembler), no in-graph HITL — checkout becomes a non-FSM two-step (`proposed_order` → `approve` → place). New per-user SSE channel for navbar cart updates and cross-run HITL events. Frontend gains two dedicated result routes (`/sync/[runId]/order`, `/cook`), a glued recipe+ingredients pair component, and two cart drawers in the navbar.

**Tech Stack:** Next.js 16 + React 19 + Tailwind v4 (web) | FastAPI + LangGraph 0.2 + motor + Anthropic SDK (orchestrator) | Go 1.25 + chi (inventory, unchanged in this plan) | MongoDB Atlas | pytest + Playwright

**Spec:** [`docs/superpowers/specs/2026-04-30-cook-or-order-redesign.md`](../specs/2026-04-30-cook-or-order-redesign.md)

**Estimated effort:** 5–7 days for one developer.

---

## How to use this plan

1. **Execute Phase 3 (repos/services/integrations) BEFORE Phase 2 (graph nodes).** Several Phase 2 nodes import classes defined in Phase 3 (`RecipesRepo`, `RunsRepo.set_results`, `InventoryClient`, `SkuResolver`). The phases are *labeled* in dependency-grouping order for readability, but the *execution* order is: **Phase 1 → Phase 3 → Phase 2 → Phase 4 → … → Phase 13.** A subagent-driven runner should follow that execution order.
2. Phases 5–11 (frontend) can start as soon as Phase 4 (backend routes) reaches the matching endpoint.
3. Each task ends with a commit. Push to GitHub at the end of every phase.
4. The TDD pattern (write failing test → run-fail → implement → run-pass → commit) is used for graph nodes, repos, services, and route handlers with non-trivial logic. Plumbing tasks (component scaffolds, route page shells, type definitions) skip the pre-test step — that's deliberate.
5. **Don't skip ahead within a phase.** Within a phase, do tasks in order.

---

## File Structure (paths from repo root)

```
apps/orchestrator/app/
├── domain/types.py                                  # MODIFY — add RecipeVariation, RecipeBundle, FoodCart, GroceryCart
├── graphs/
│   ├── state.py                                     # MODIFY — extend OrchestratorState
│   ├── cook_or_order.py                             # CREATE — new graph wiring
│   ├── image_to_cart.py                             # DELETE (Phase 13)
│   └── nodes/
│       ├── vision.py                                # CREATE — replaces ingredient_extractor
│       ├── recipe_generator.py                      # CREATE
│       ├── restaurant_finder.py                     # CREATE
│       ├── assembler.py                             # CREATE
│       ├── meal_fetcher.py                          # MODIFY — parameterize query
│       ├── ingredient_extractor.py                  # DELETE (replaced by vision.py)
│       ├── procurement_agent.py                     # DELETE (logic extracted to services/sku_resolver.py)
│       └── cart_builder.py                          # DELETE (logic extracted to services/sku_resolver.py)
├── services/
│   ├── __init__.py                                  # CREATE
│   ├── sku_resolver.py                              # CREATE — extracted ingredient→SKU mapping
│   └── macros_remaining.py                          # CREATE — for /api/v1/macros/remaining
├── integrations/
│   └── inventory.py                                 # CREATE — InventoryClient (HTTP→Go)
├── db/repos/
│   ├── recipes_repo.py                              # CREATE — recipe_cache with TTL
│   └── carts_repo.py                                # CREATE — food_carts + grocery_carts
├── routes/
│   ├── image_flow.py                                # CREATE — POST /image-flow, GET /sync/{run_id}/results
│   ├── carts.py                                     # CREATE — food + grocery cart endpoints
│   ├── macros.py                                    # CREATE — GET /macros/remaining
│   ├── users_events.py                              # CREATE — user-channel SSE
│   ├── proposed_orders.py                           # MODIFY — generalize to handle food + grocery
│   └── sync.py                                      # MODIFY — emit cooking_state events
├── core/sse.py                                      # MODIFY — add subscribe_user/publish_user
└── main.py                                          # MODIFY — register new routes

apps/orchestrator/tests/unit/
├── test_vision.py                                   # CREATE
├── test_recipe_generator.py                         # CREATE
├── test_restaurant_finder.py                        # CREATE
├── test_assembler.py                                # CREATE
├── test_sku_resolver.py                             # CREATE
├── test_macros_remaining.py                         # CREATE
├── test_carts_repo.py                               # CREATE
├── test_recipes_repo.py                             # CREATE
├── test_inventory_client.py                         # CREATE
├── test_carts_routes.py                             # CREATE
├── test_image_flow_routes.py                        # CREATE
├── test_users_events_routes.py                      # CREATE
├── test_meal_fetcher.py                             # MODIFY (parameterized query)
├── test_ingredient_extractor.py                     # DELETE (Phase 13)
├── test_cart_builder.py                             # DELETE (Phase 13)

apps/web/
├── app/
│   ├── dashboard/page.tsx                           # MODIFY — Cook-or-Order entry card
│   ├── sync/[runId]/
│   │   ├── page.tsx                                 # MODIFY — replace SyncEventStream
│   │   ├── order/page.tsx                           # CREATE
│   │   └── cook/page.tsx                            # CREATE
│   └── layout.tsx                                   # MODIFY — add navbar with dual cart
├── components/
│   ├── CookingPill.tsx                              # CREATE
│   ├── ChoiceScreen.tsx                             # CREATE
│   ├── RestaurantCard.tsx                           # CREATE
│   ├── RecipeCard.tsx                               # CREATE
│   ├── IngredientsCard.tsx                          # CREATE
│   ├── IngredientRow.tsx                            # CREATE
│   ├── NavCart.tsx                                  # CREATE
│   ├── CartDrawer.tsx                               # CREATE
│   ├── HITLApprovalCard.tsx                         # MODIFY — listen to user-channel SSE too
│   └── SyncEventStream.tsx                          # DELETE (Phase 13)
├── lib/
│   ├── api/carts.ts                                 # CREATE
│   ├── api/imageFlow.ts                             # CREATE
│   ├── useUserSSE.ts                                # CREATE
│   └── schemas.ts                                   # MODIFY — new Zod types

apps/web/tests/e2e/
├── cook-or-order.spec.ts                            # CREATE
└── dual-cart.spec.ts                                # CREATE
```

---

## Phase 1 — Domain types & state schema

### Task 1: Add recipe domain types

**Files:**
- Modify: `apps/orchestrator/app/domain/types.py`
- Test: `apps/orchestrator/tests/unit/test_domain_types.py`

- [ ] **Step 1: Write the failing test**

Append to `apps/orchestrator/tests/unit/test_domain_types.py`:

```python
def test_recipe_variation_validates_kind() -> None:
    from app.domain.types import RecipeIngredient, RecipeVariation
    rv = RecipeVariation(
        kind="classic_ghar",
        title="Classic Ghar-Style",
        summary="Slow-cooked at home",
        time_min=40,
        instructions=["sauté onions", "add tomato"],
        ingredients=[RecipeIngredient(name="onion", qty_value=2, qty_unit="medium")],
    )
    assert rv.kind == "classic_ghar"
    with pytest.raises(ValidationError):
        RecipeVariation(
            kind="not_a_kind",  # type: ignore[arg-type]
            title="x", summary="x", time_min=1, instructions=[], ingredients=[],
        )


def test_recipe_bundle_requires_classic_ghar() -> None:
    from app.domain.types import RecipeBundle, RecipeIngredient, RecipeVariation
    classic = RecipeVariation(
        kind="classic_ghar", title="t", summary="s", time_min=1,
        instructions=["x"], ingredients=[RecipeIngredient(name="onion", qty_value=1, qty_unit="x")],
    )
    bundle = RecipeBundle(dish_name="Butter Chicken", variations=[classic])
    assert bundle.variations[0].kind == "classic_ghar"
    with pytest.raises(ValidationError, match="classic_ghar"):
        RecipeBundle(dish_name="x", variations=[])
```

- [ ] **Step 2: Run test, verify it fails**

```
cd apps/orchestrator && uv run pytest tests/unit/test_domain_types.py -v -k "recipe"
```
Expected: FAIL — `RecipeVariation` / `RecipeBundle` / `RecipeIngredient` not defined.

- [ ] **Step 3: Add types**

Append to `apps/orchestrator/app/domain/types.py`:

```python
RecipeKind = Literal[
    "15_min_hack",
    "classic_ghar",
    "dhaba_style",
    "macro_boost",
    "sattvik_jain",
    "pressure_cooker",
]


class RecipeIngredient(BaseModel):
    name: str
    qty_value: float
    qty_unit: str
    in_pantry: bool = False


class RecipeVariation(BaseModel):
    kind: RecipeKind
    title: str
    summary: str
    time_min: int
    instructions: list[str]
    ingredients: list[RecipeIngredient]
    macros: MacroSummary | None = None
    notes: str | None = None


class RecipeBundle(BaseModel):
    dish_name: str
    variations: list[RecipeVariation]

    @field_validator("variations")
    @classmethod
    def must_include_classic_ghar(cls, v: list[RecipeVariation]) -> list[RecipeVariation]:
        if not any(r.kind == "classic_ghar" for r in v):
            raise ValueError("RecipeBundle must include a classic_ghar variation")
        return v
```

If `field_validator` and `Literal` aren't imported, add: `from pydantic import field_validator` and `from typing import Literal`.

- [ ] **Step 4: Run test, verify it passes**

```
cd apps/orchestrator && uv run pytest tests/unit/test_domain_types.py -v -k "recipe"
```
Expected: 2 passed.

- [ ] **Step 5: Commit**

```bash
git add apps/orchestrator/app/domain/types.py apps/orchestrator/tests/unit/test_domain_types.py
git commit -m "feat(orchestrator): add RecipeBundle / RecipeVariation domain types"
```

### Task 2: Add cart domain types

**Files:**
- Modify: `apps/orchestrator/app/domain/types.py`
- Test: `apps/orchestrator/tests/unit/test_domain_types.py`

- [ ] **Step 1: Write the failing test**

Append to `apps/orchestrator/tests/unit/test_domain_types.py`:

```python
def test_food_cart_enforces_single_restaurant_when_lines_exist() -> None:
    from app.domain.types import FoodCart, FoodCartLine
    cart = FoodCart(
        user_id="u1",
        restaurant_id="r1",
        lines=[FoodCartLine(item_id="i1", name="Biryani", qty=1, price_inr=300)],
        total_inr=300,
    )
    assert cart.restaurant_id == "r1"
    # Empty cart can be agnostic — restaurant_id may be None
    empty = FoodCart(user_id="u1", restaurant_id=None, lines=[], total_inr=0)
    assert empty.lines == []


def test_grocery_cart_lines_carry_optional_recipe_id() -> None:
    from app.domain.types import GroceryCart, GroceryCartLine
    cart = GroceryCart(
        user_id="u1",
        lines=[
            GroceryCartLine(sku_id="s1", name="Onion 1kg", qty=2, price_inr=40, source_recipe_id="rec_1"),
            GroceryCartLine(sku_id="s2", name="Salt", qty=1, price_inr=20, source_recipe_id=None),
        ],
        total_inr=100,
    )
    assert cart.lines[0].source_recipe_id == "rec_1"
    assert cart.lines[1].source_recipe_id is None
```

- [ ] **Step 2: Run test, verify it fails**

```
cd apps/orchestrator && uv run pytest tests/unit/test_domain_types.py -v -k "cart"
```
Expected: FAIL — types not defined.

- [ ] **Step 3: Add types**

Append to `apps/orchestrator/app/domain/types.py`:

```python
class FoodCartLine(BaseModel):
    item_id: str
    name: str
    qty: int
    price_inr: float


class FoodCart(BaseModel):
    user_id: str
    restaurant_id: str | None
    lines: list[FoodCartLine]
    total_inr: float


class GroceryCartLine(BaseModel):
    sku_id: str
    name: str
    qty: int
    price_inr: float
    source_recipe_id: str | None = None


class GroceryCart(BaseModel):
    user_id: str
    lines: list[GroceryCartLine]
    total_inr: float
```

- [ ] **Step 4: Run test, verify it passes**

```
cd apps/orchestrator && uv run pytest tests/unit/test_domain_types.py -v -k "cart"
```
Expected: 2 passed.

- [ ] **Step 5: Commit**

```bash
git add apps/orchestrator/app/domain/types.py apps/orchestrator/tests/unit/test_domain_types.py
git commit -m "feat(orchestrator): add FoodCart / GroceryCart domain types"
```

### Task 3: Extend OrchestratorState with results + dish_name

**Files:**
- Modify: `apps/orchestrator/app/graphs/state.py`

- [ ] **Step 1: Read current state**

```
cd apps/orchestrator && cat app/graphs/state.py
```

- [ ] **Step 2: Add fields**

In `apps/orchestrator/app/graphs/state.py`, extend the `OrchestratorState` TypedDict:

```python
class OrchestratorState(TypedDict, total=False):
    # ... existing fields ...
    dish_name: str
    recipes: list[RecipeVariation]
    order_candidates: list[MealCandidate]
```

Add `RecipeVariation` to the existing imports from `app.domain.types`.

- [ ] **Step 3: Verify mypy still passes**

```
cd apps/orchestrator && uv run mypy app
```
Expected: 0 errors.

- [ ] **Step 4: Commit**

```bash
git add apps/orchestrator/app/graphs/state.py
git commit -m "feat(orchestrator): extend OrchestratorState with image-flow result fields"
```

---

## Phase 2 — Backend graph nodes (TDD)

### Task 4: VisionNode (replaces IngredientExtractor)

**Files:**
- Create: `apps/orchestrator/app/graphs/nodes/vision.py`
- Test: `apps/orchestrator/tests/unit/test_vision.py`

The new node calls the LLM once with a tool-use schema that emits `{dish_name, ingredients[]}`.

- [ ] **Step 1: Write the failing test**

Create `apps/orchestrator/tests/unit/test_vision.py`:

```python
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.domain.types import IngredientItem
from app.graphs.nodes.vision import VisionNode
from app.graphs.state import OrchestratorState


@pytest.mark.asyncio
async def test_vision_node_extracts_dish_name_and_ingredients() -> None:
    llm = MagicMock()
    llm.identify_dish_and_ingredients = AsyncMock(
        return_value=(
            "Butter Chicken",
            [IngredientItem(name="chicken", qty_text="500g")],
        )
    )
    node = VisionNode(llm=llm)
    state: OrchestratorState = {
        "image_bytes": b"\xff\xd8\xff",
        "user_id": "u1",
        "run_id": "r1",
        "graph_type": "cook_or_order",
    }
    out = await node(state)
    assert out["dish_name"] == "Butter Chicken"
    assert out["ingredients"][0].name == "chicken"
    llm.identify_dish_and_ingredients.assert_awaited_once_with(b"\xff\xd8\xff")
```

- [ ] **Step 2: Run, verify FAIL**

```
cd apps/orchestrator && uv run pytest tests/unit/test_vision.py -v
```
Expected: FAIL — module / class not found.

- [ ] **Step 3: Create the node**

Create `apps/orchestrator/app/graphs/nodes/vision.py`:

```python
from app.graphs.state import OrchestratorState
from app.llm.provider import LLMProvider


class VisionNode:
    """Single vision LLM call: image bytes → dish name + raw ingredients."""

    def __init__(self, *, llm: LLMProvider) -> None:
        self._llm = llm

    async def __call__(self, state: OrchestratorState) -> OrchestratorState:
        image_bytes = state["image_bytes"]
        dish_name, ingredients = await self._llm.identify_dish_and_ingredients(image_bytes)
        return {**state, "dish_name": dish_name, "ingredients": ingredients}
```

- [ ] **Step 4: Add the LLM method on the provider Protocol**

Modify `apps/orchestrator/app/llm/provider.py`:

```python
class LLMProvider(Protocol):
    name: str
    async def extract_ingredients(self, image_bytes: bytes) -> list[IngredientItem]: ...
    async def identify_dish_and_ingredients(
        self, image_bytes: bytes
    ) -> tuple[str, list[IngredientItem]]: ...
    async def chat_json(self, *, system: str, user: str, schema: dict[str, Any]) -> dict[str, Any]: ...
```

Then implement on each provider. For `apps/orchestrator/app/llm/anthropic_provider.py`, add a method that uses the existing `_sniff_image_media_type` helper and a new tool schema that emits `{dish_name, ingredients}`:

```python
IDENTIFY_TOOL: ToolParam = {
    "name": "emit_dish_and_ingredients",
    "description": "Identify the dish in the photo and emit its raw ingredients.",
    "input_schema": {
        "type": "object",
        "properties": {
            "dish_name": {"type": "string", "description": "Common name of the dish, e.g. 'Butter Chicken'."},
            "ingredients": EXTRACT_TOOL["input_schema"]["properties"]["ingredients"],
        },
        "required": ["dish_name", "ingredients"],
    },
}

_IDENTIFY_TOOL_CHOICE: ToolChoiceToolParam = {"type": "tool", "name": "emit_dish_and_ingredients"}


async def identify_dish_and_ingredients(
    self, image_bytes: bytes
) -> tuple[str, list[IngredientItem]]:
    media_type = _sniff_image_media_type(image_bytes)
    b64 = base64.b64encode(image_bytes).decode()
    response = await self._client.messages.create(
        model=self._model,
        max_tokens=1024,
        tools=[IDENTIFY_TOOL],
        tool_choice=_IDENTIFY_TOOL_CHOICE,
        messages=[{
            "role": "user",
            "content": [
                {"type": "image", "source": {"type": "base64", "media_type": media_type, "data": b64}},
                {"type": "text", "text": (
                    "Identify the dish shown in this image and list every distinct raw ingredient. "
                    "Use the emit_dish_and_ingredients tool. Use the dish's common name (e.g. 'Butter Chicken')."
                )},
            ],
        }],
    )
    for block in response.content:
        is_tool_use = isinstance(block, ToolUseBlock) or getattr(block, "type", None) == "tool_use"
        if is_tool_use and getattr(block, "name", None) == "emit_dish_and_ingredients":
            raw_input = cast(dict[str, Any], block.input)
            try:
                ingredients = [IngredientItem(**i) for i in raw_input["ingredients"]]
                return raw_input["dish_name"], ingredients
            except (KeyError, TypeError, ValidationError) as exc:
                raise ValueError(f"AnthropicProvider: unexpected tool input: {raw_input!r}") from exc
    raise ValueError("AnthropicProvider: no emit_dish_and_ingredients tool_use block")
```

For Gemini and OpenAI providers: add an analogous `identify_dish_and_ingredients` that calls `chat_json` with a JSON schema requiring `dish_name` (string) + `ingredients` (array). Reuse the existing image-as-base64 plumbing those providers already have for `extract_ingredients`.

- [ ] **Step 5: Run, verify PASS**

```
cd apps/orchestrator && uv run pytest tests/unit/test_vision.py -v
```
Expected: 1 passed.

- [ ] **Step 6: Commit**

```bash
git add apps/orchestrator/app/graphs/nodes/vision.py apps/orchestrator/tests/unit/test_vision.py apps/orchestrator/app/llm/
git commit -m "feat(orchestrator): VisionNode + LLM identify_dish_and_ingredients"
```

### Task 5: RecipeGenerator node

**Files:**
- Create: `apps/orchestrator/app/graphs/nodes/recipe_generator.py`
- Test: `apps/orchestrator/tests/unit/test_recipe_generator.py`

- [ ] **Step 1: Write the failing test**

Create `apps/orchestrator/tests/unit/test_recipe_generator.py`:

```python
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.domain.types import RecipeBundle, RecipeIngredient, RecipeVariation
from app.graphs.nodes.recipe_generator import RecipeGenerator
from app.graphs.state import OrchestratorState


def _classic(name: str = "Butter Chicken") -> RecipeVariation:
    return RecipeVariation(
        kind="classic_ghar", title="Classic", summary="Home-style", time_min=40,
        instructions=["x"], ingredients=[RecipeIngredient(name="chicken", qty_value=500, qty_unit="g")],
    )


@pytest.mark.asyncio
async def test_recipe_generator_uses_cache_hit() -> None:
    cache = MagicMock()
    cache.get = AsyncMock(return_value=RecipeBundle(dish_name="Butter Chicken", variations=[_classic()]))
    cache.set = AsyncMock()
    llm = MagicMock()
    llm.chat_json = AsyncMock()
    node = RecipeGenerator(llm=llm, cache=cache)
    state: OrchestratorState = {
        "dish_name": "Butter Chicken", "ingredients": [],
        "user_id": "u1", "run_id": "r1", "graph_type": "cook_or_order",
    }
    out = await node(state)
    assert len(out["recipes"]) == 1
    llm.chat_json.assert_not_awaited()


@pytest.mark.asyncio
async def test_recipe_generator_calls_llm_on_cache_miss_and_writes_through() -> None:
    cache = MagicMock()
    cache.get = AsyncMock(return_value=None)
    cache.set = AsyncMock()
    llm = MagicMock()
    llm.chat_json = AsyncMock(return_value={
        "dish_name": "Butter Chicken",
        "variations": [{
            "kind": "classic_ghar", "title": "Classic", "summary": "s",
            "time_min": 40, "instructions": ["x"],
            "ingredients": [{"name": "chicken", "qty_value": 500, "qty_unit": "g"}],
        }],
    })
    node = RecipeGenerator(llm=llm, cache=cache)
    state: OrchestratorState = {
        "dish_name": "Butter Chicken", "ingredients": [],
        "user_id": "u1", "run_id": "r1", "graph_type": "cook_or_order",
    }
    out = await node(state)
    assert len(out["recipes"]) == 1
    llm.chat_json.assert_awaited_once()
    cache.set.assert_awaited_once()
```

- [ ] **Step 2: Run, verify FAIL**

```
cd apps/orchestrator && uv run pytest tests/unit/test_recipe_generator.py -v
```
Expected: FAIL — module not found.

- [ ] **Step 3: Implement the node**

Create `apps/orchestrator/app/graphs/nodes/recipe_generator.py`:

```python
from app.db.repos.recipes_repo import RecipesRepo
from app.domain.types import RecipeBundle
from app.graphs.state import OrchestratorState
from app.llm.provider import LLMProvider

_RECIPE_SCHEMA = {
    "type": "object",
    "properties": {
        "dish_name": {"type": "string"},
        "variations": {
            "type": "array",
            "minItems": 1,
            "maxItems": 6,
            "items": {
                "type": "object",
                "properties": {
                    "kind": {
                        "type": "string",
                        "enum": [
                            "15_min_hack", "classic_ghar", "dhaba_style",
                            "macro_boost", "sattvik_jain", "pressure_cooker",
                        ],
                    },
                    "title": {"type": "string"},
                    "summary": {"type": "string"},
                    "time_min": {"type": "integer"},
                    "instructions": {"type": "array", "items": {"type": "string"}},
                    "ingredients": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "name": {"type": "string"},
                                "qty_value": {"type": "number"},
                                "qty_unit": {"type": "string"},
                            },
                            "required": ["name", "qty_value", "qty_unit"],
                        },
                    },
                    "macros": {
                        "type": "object",
                        "properties": {
                            "protein_g": {"type": "number"},
                            "calories": {"type": "number"},
                        },
                    },
                    "notes": {"type": "string"},
                },
                "required": ["kind", "title", "summary", "time_min", "instructions", "ingredients"],
            },
        },
    },
    "required": ["dish_name", "variations"],
}

_SYSTEM_PROMPT = (
    "You are an Indian home-cooking expert. Given a dish name, emit 1–6 viable recipe variations. "
    "ALWAYS include a 'classic_ghar' variation. Only emit other kinds if they produce a meaningfully "
    "different recipe for this dish (e.g. don't emit 'pressure_cooker' for a salad, don't emit "
    "'15_min_hack' if the dish genuinely takes longer). Use canonical short ingredient names "
    "('tomato', 'onion', 'paneer') — not descriptive ones ('ripe red tomatoes')."
)


class RecipeGenerator:
    def __init__(self, *, llm: LLMProvider, cache: RecipesRepo) -> None:
        self._llm = llm
        self._cache = cache

    async def __call__(self, state: OrchestratorState) -> OrchestratorState:
        dish = state["dish_name"]
        cached = await self._cache.get(dish)
        if cached is not None:
            return {**state, "recipes": cached.variations}
        raw = await self._llm.chat_json(
            system=_SYSTEM_PROMPT,
            user=f"Generate recipe variations for: {dish}",
            schema=_RECIPE_SCHEMA,
        )
        bundle = RecipeBundle(**raw)
        await self._cache.set(dish, bundle)
        return {**state, "recipes": bundle.variations}
```

- [ ] **Step 4: Run, verify PASS**

```
cd apps/orchestrator && uv run pytest tests/unit/test_recipe_generator.py -v
```
Expected: 2 passed. (Note: this depends on Task 11 — `RecipesRepo` — being importable. The test mocks the repo so it works without the real implementation.)

- [ ] **Step 5: Commit**

```bash
git add apps/orchestrator/app/graphs/nodes/recipe_generator.py apps/orchestrator/tests/unit/test_recipe_generator.py
git commit -m "feat(orchestrator): RecipeGenerator node with cache + LLM viability filter"
```

### Task 6: RestaurantFinder node + parameterize MealFetcher

**Files:**
- Create: `apps/orchestrator/app/graphs/nodes/restaurant_finder.py`
- Modify: `apps/orchestrator/app/graphs/nodes/meal_fetcher.py`
- Test: `apps/orchestrator/tests/unit/test_restaurant_finder.py`
- Test: `apps/orchestrator/tests/unit/test_meal_fetcher.py`

- [ ] **Step 1: Write the failing test for RestaurantFinder**

Create `apps/orchestrator/tests/unit/test_restaurant_finder.py`:

```python
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.domain.types import MenuItem, Restaurant
from app.graphs.nodes.restaurant_finder import RestaurantFinder
from app.graphs.state import OrchestratorState


@pytest.mark.asyncio
async def test_restaurant_finder_uses_dish_name_as_query() -> None:
    mcp = MagicMock()
    mcp.search_restaurants = AsyncMock(return_value=[
        Restaurant(id="r1", name="Tandoor Hut", cuisine="north_indian", description="Best butter chicken"),
        Restaurant(id="r2", name="Curry Pot",   cuisine="north_indian", description="Authentic"),
    ])
    mcp.list_menu = AsyncMock(return_value=[
        MenuItem(id="i1", restaurant_id="r1", name="Butter Chicken", description="creamy", price_inr=320),
    ])
    node = RestaurantFinder(mcp=mcp, max_restaurants=3)
    state: OrchestratorState = {
        "dish_name": "Butter Chicken",
        "user_id": "u1", "run_id": "r1", "graph_type": "cook_or_order",
    }
    out = await node(state)
    mcp.search_restaurants.assert_awaited_once_with(
        location="Vashi, Navi Mumbai", query="Butter Chicken"
    )
    assert len(out["order_candidates"]) >= 1
    assert out["order_candidates"][0].item.name == "Butter Chicken"
```

- [ ] **Step 2: Run, verify FAIL**

```
cd apps/orchestrator && uv run pytest tests/unit/test_restaurant_finder.py -v
```
Expected: FAIL — module not found.

- [ ] **Step 3: Implement RestaurantFinder**

Create `apps/orchestrator/app/graphs/nodes/restaurant_finder.py`:

```python
from app.domain.types import MealCandidate
from app.graphs.state import OrchestratorState
from app.mcp.client import MCPCommerceClient


class RestaurantFinder:
    """Searches restaurants matching the identified dish_name and emits
    MealCandidate rows ranked by relevance (top N)."""

    def __init__(self, *, mcp: MCPCommerceClient, max_restaurants: int = 5) -> None:
        self._mcp = mcp
        self._n = max_restaurants

    async def __call__(self, state: OrchestratorState) -> OrchestratorState:
        dish = state["dish_name"]
        restaurants = await self._mcp.search_restaurants(
            location="Vashi, Navi Mumbai", query=dish
        )
        candidates: list[MealCandidate] = []
        for r in restaurants[: self._n]:
            menu = await self._mcp.list_menu(r.id)
            # Pick the menu item whose name contains the dish substring (case-insensitive)
            match = next(
                (m for m in menu if dish.lower() in m.name.lower()),
                None,
            )
            if match is None and menu:
                match = menu[0]  # fallback: first item
            if match is not None:
                candidates.append(MealCandidate(
                    restaurant_id=r.id,
                    restaurant_name=r.name,
                    item=match,
                ))
        return {**state, "order_candidates": candidates}
```

- [ ] **Step 4: Run, verify PASS**

```
cd apps/orchestrator && uv run pytest tests/unit/test_restaurant_finder.py -v
```
Expected: 1 passed.

- [ ] **Step 5: Modify MealFetcher to accept query parameter**

Edit `apps/orchestrator/app/graphs/nodes/meal_fetcher.py` constructor to take an optional `query: str = "protein"`:

```python
class MealFetcher:
    def __init__(
        self, *, mcp: MCPCommerceClient, max_restaurants: int = 3, query: str = "protein"
    ) -> None:
        self._mcp = mcp
        self._n = max_restaurants
        self._query = query

    async def __call__(self, state: OrchestratorState) -> OrchestratorState:
        restaurants = await self._mcp.search_restaurants(
            location="Vashi, Navi Mumbai", query=self._query
        )
        # ... rest unchanged
```

- [ ] **Step 6: Update existing meal_fetcher test to assert query is passed through**

Edit `apps/orchestrator/tests/unit/test_meal_fetcher.py` and add:

```python
@pytest.mark.asyncio
async def test_meal_fetcher_accepts_custom_query() -> None:
    mcp = MagicMock()
    mcp.search_restaurants = AsyncMock(return_value=[])
    node = MealFetcher(mcp=mcp, query="biryani")
    state: OrchestratorState = {
        "user_id": "u1", "run_id": "r1", "graph_type": "daily_sync",
    }
    await node(state)
    mcp.search_restaurants.assert_awaited_once_with(
        location="Vashi, Navi Mumbai", query="biryani"
    )
```

- [ ] **Step 7: Run all node tests, verify PASS**

```
cd apps/orchestrator && uv run pytest tests/unit/test_restaurant_finder.py tests/unit/test_meal_fetcher.py -v
```
Expected: all green.

- [ ] **Step 8: Commit**

```bash
git add apps/orchestrator/app/graphs/nodes/restaurant_finder.py apps/orchestrator/app/graphs/nodes/meal_fetcher.py apps/orchestrator/tests/unit/test_restaurant_finder.py apps/orchestrator/tests/unit/test_meal_fetcher.py
git commit -m "feat(orchestrator): RestaurantFinder + parameterize MealFetcher query"
```

### Task 7: Assembler node (pantry cross-ref)

**Files:**
- Create: `apps/orchestrator/app/graphs/nodes/assembler.py`
- Test: `apps/orchestrator/tests/unit/test_assembler.py`

- [ ] **Step 1: Write the failing test**

Create `apps/orchestrator/tests/unit/test_assembler.py`:

```python
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.domain.types import RecipeIngredient, RecipeVariation
from app.graphs.nodes.assembler import Assembler
from app.graphs.state import OrchestratorState


def _recipe(*ings: tuple[str, float, str]) -> RecipeVariation:
    return RecipeVariation(
        kind="classic_ghar", title="t", summary="s", time_min=1, instructions=["x"],
        ingredients=[RecipeIngredient(name=n, qty_value=v, qty_unit=u) for n, v, u in ings],
    )


def _empty_nutrition_mock() -> MagicMock:
    m = MagicMock()
    m.estimate = AsyncMock(side_effect=Exception("no candidate, not called"))
    return m


@pytest.mark.asyncio
async def test_assembler_marks_ingredients_in_pantry_case_insensitive() -> None:
    item1 = MagicMock(); item1.name = "Onion";  item1.qty = 2
    item2 = MagicMock(); item2.name = "garlic"; item2.qty = 1
    inventory = MagicMock()
    inventory.list_pantry = AsyncMock(return_value=[item1, item2])

    runs_repo = MagicMock(); runs_repo.set_results = AsyncMock()

    node = Assembler(inventory=inventory, nutrition=_empty_nutrition_mock(), runs_repo=runs_repo)
    recipe = _recipe(("onion", 2, "medium"), ("paneer", 200, "g"))
    state: OrchestratorState = {
        "user_id": "u1", "run_id": "r1", "graph_type": "cook_or_order",
        "clerk_jwt": "fake.jwt",
        "dish_name": "Paneer Curry",
        "recipes": [recipe],
        "order_candidates": [],
    }
    out = await node(state)
    onion_ing = out["recipes"][0].ingredients[0]
    paneer_ing = out["recipes"][0].ingredients[1]
    assert onion_ing.in_pantry is True
    assert paneer_ing.in_pantry is False
    runs_repo.set_results.assert_awaited_once()


@pytest.mark.asyncio
async def test_assembler_skips_pantry_items_with_zero_qty() -> None:
    item = MagicMock(); item.name = "onion"; item.qty = 0
    inventory = MagicMock()
    inventory.list_pantry = AsyncMock(return_value=[item])
    runs_repo = MagicMock(); runs_repo.set_results = AsyncMock()
    node = Assembler(inventory=inventory, nutrition=_empty_nutrition_mock(), runs_repo=runs_repo)
    recipe = _recipe(("onion", 1, "x"))
    out = await node({
        "user_id": "u1", "run_id": "r1", "graph_type": "cook_or_order",
        "clerk_jwt": "fake.jwt",
        "dish_name": "X", "recipes": [recipe], "order_candidates": [],
    })
    assert out["recipes"][0].ingredients[0].in_pantry is False
```

- [ ] **Step 2: Run, verify FAIL**

```
cd apps/orchestrator && uv run pytest tests/unit/test_assembler.py -v
```
Expected: FAIL.

- [ ] **Step 3: Implement Assembler**

Create `apps/orchestrator/app/graphs/nodes/assembler.py`:

```python
from app.db.repos.runs_repo import RunsRepo
from app.graphs.state import OrchestratorState
from app.integrations.inventory import InventoryClient
from app.integrations.nutrition import NutritionEstimator


class Assembler:
    """Final node of cook_or_order: cross-references each recipe ingredient
    against the user's pantry, estimates macros for each restaurant candidate,
    and persists the assembled run results."""

    def __init__(
        self, *,
        inventory: InventoryClient,
        nutrition: NutritionEstimator,
        runs_repo: RunsRepo,
    ) -> None:
        self._inventory = inventory
        self._nutrition = nutrition
        self._runs_repo = runs_repo

    async def __call__(self, state: OrchestratorState) -> OrchestratorState:
        user_id = state["user_id"]
        run_id = state["run_id"]
        pantry = await self._inventory.list_pantry(user_id)
        pantry_names = {p.name.strip().lower() for p in pantry if p.qty > 0}

        for recipe in state.get("recipes", []):
            for ing in recipe.ingredients:
                ing.in_pantry = ing.name.strip().lower() in pantry_names

        candidates = state.get("order_candidates", [])
        for c in candidates:
            try:
                est = await self._nutrition.estimate(c.item.description)
                c.estimated_protein_g = est.protein_g
                c.estimated_calories = est.calories
            except Exception:
                # Graceful: leave estimates as None; UI will hide macro badge.
                pass

        await self._runs_repo.set_results(
            run_id=run_id,
            results={
                "dish_name": state.get("dish_name"),
                "restaurants": [c.model_dump() for c in candidates],
                "recipes": [r.model_dump() for r in state.get("recipes", [])],
            },
        )
        return state
```

Update the test in Step 1 to inject a `nutrition` mock alongside `inventory` and `runs_repo`. Add a third test asserting that estimated macros land on the persisted `restaurants[]`:

```python
@pytest.mark.asyncio
async def test_assembler_estimates_macros_for_each_restaurant_candidate() -> None:
    from app.domain.types import MealCandidate, MenuItem
    from app.integrations.nutrition import NutritionResult

    inv = MagicMock(); inv.list_pantry = AsyncMock(return_value=[])
    nut = MagicMock()
    nut.estimate = AsyncMock(return_value=NutritionResult(
        protein_g=32, calories=520, carbs_g=40, fat_g=18, raw={},
    ))
    runs = MagicMock(); runs.set_results = AsyncMock()
    node = Assembler(inventory=inv, nutrition=nut, runs_repo=runs)
    candidate = MealCandidate(
        restaurant_id="r1", restaurant_name="R",
        item=MenuItem(id="i", restaurant_id="r1", name="x", description="500g chicken", price_inr=320),
    )
    out = await node({
        "user_id": "u1", "run_id": "r1", "graph_type": "cook_or_order",
        "clerk_jwt": "fake.jwt",
        "dish_name": "x", "recipes": [], "order_candidates": [candidate],
    })
    assert out["order_candidates"][0].estimated_protein_g == 32
    assert out["order_candidates"][0].estimated_calories == 520
```

The `MealCandidate` type needs `estimated_protein_g: float | None = None` and `estimated_calories: float | None = None` fields if not already present — check `app/domain/types.py` and add them via the existing pattern alongside `nutrition_unverified`.

- [ ] **Step 4: Run, verify PASS**

```
cd apps/orchestrator && uv run pytest tests/unit/test_assembler.py -v
```
Expected: 2 passed.

- [ ] **Step 5: Commit**

```bash
git add apps/orchestrator/app/graphs/nodes/assembler.py apps/orchestrator/tests/unit/test_assembler.py
git commit -m "feat(orchestrator): Assembler node with pantry cross-reference"
```

### Task 8: Wire the cook_or_order graph

**Files:**
- Create: `apps/orchestrator/app/graphs/cook_or_order.py`
- Test: `apps/orchestrator/tests/unit/test_cook_or_order_graph.py`

- [ ] **Step 1: Write the integration test**

Create `apps/orchestrator/tests/unit/test_cook_or_order_graph.py`:

```python
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.domain.types import (
    IngredientItem, MealCandidate, MenuItem, RecipeBundle, RecipeIngredient,
    RecipeVariation, Restaurant,
)
from app.graphs.cook_or_order import build_cook_or_order_graph


@pytest.mark.asyncio
async def test_cook_or_order_graph_runs_end_to_end_with_mocks() -> None:
    llm = MagicMock()
    llm.identify_dish_and_ingredients = AsyncMock(return_value=(
        "Butter Chicken", [IngredientItem(name="chicken", qty_text="500g")],
    ))
    llm.chat_json = AsyncMock(return_value={
        "dish_name": "Butter Chicken",
        "variations": [{
            "kind": "classic_ghar", "title": "Classic", "summary": "s",
            "time_min": 40, "instructions": ["x"],
            "ingredients": [{"name": "chicken", "qty_value": 500, "qty_unit": "g"}],
        }],
    })

    mcp = MagicMock()
    mcp.search_restaurants = AsyncMock(return_value=[
        Restaurant(id="r1", name="Tandoor", cuisine="north_indian", description="x"),
    ])
    mcp.list_menu = AsyncMock(return_value=[
        MenuItem(id="i1", restaurant_id="r1", name="Butter Chicken", description="x", price_inr=320),
    ])

    cache = MagicMock()
    cache.get = AsyncMock(return_value=None)
    cache.set = AsyncMock()

    inventory = MagicMock()
    inventory.list_pantry = AsyncMock(return_value=[])

    from app.integrations.nutrition import NutritionResult
    nutrition = MagicMock()
    nutrition.estimate = AsyncMock(return_value=NutritionResult(
        protein_g=32, calories=520, carbs_g=40, fat_g=18, raw={},
    ))

    runs_repo = MagicMock(); runs_repo.set_results = AsyncMock()

    graph = build_cook_or_order_graph(
        llm=llm, mcp=mcp, recipes_repo=cache, inventory=inventory,
        nutrition=nutrition, runs_repo=runs_repo, checkpointer=None,
    )
    final = await graph.ainvoke(
        {"user_id": "u1", "run_id": "r1", "graph_type": "cook_or_order",
         "image_bytes": b"\xff\xd8\xff"},
        config={"configurable": {"thread_id": "r1"}},
    )
    assert final["dish_name"] == "Butter Chicken"
    assert len(final["recipes"]) >= 1
    assert len(final["order_candidates"]) >= 1
    runs_repo.set_results.assert_awaited_once()
```

- [ ] **Step 2: Run, verify FAIL**

```
cd apps/orchestrator && uv run pytest tests/unit/test_cook_or_order_graph.py -v
```
Expected: FAIL.

- [ ] **Step 3: Build the graph**

Create `apps/orchestrator/app/graphs/cook_or_order.py`:

```python
from typing import Any

from langgraph.graph import END, START, StateGraph

from app.db.repos.recipes_repo import RecipesRepo
from app.db.repos.runs_repo import RunsRepo
from app.graphs.nodes.assembler import Assembler
from app.graphs.nodes.recipe_generator import RecipeGenerator
from app.graphs.nodes.restaurant_finder import RestaurantFinder
from app.graphs.nodes.vision import VisionNode
from app.graphs.state import OrchestratorState
from app.integrations.inventory import InventoryClient
from app.integrations.nutrition import NutritionEstimator
from app.llm.provider import LLMProvider
from app.mcp.client import MCPCommerceClient


def build_cook_or_order_graph(
    *,
    llm: LLMProvider,
    mcp: MCPCommerceClient,
    recipes_repo: RecipesRepo,
    inventory: InventoryClient,
    nutrition: NutritionEstimator,
    runs_repo: RunsRepo,
    checkpointer: Any | None,
) -> Any:
    g = StateGraph(OrchestratorState)
    g.add_node("vision", VisionNode(llm=llm))
    g.add_node("recipes", RecipeGenerator(llm=llm, cache=recipes_repo))
    g.add_node("restaurants", RestaurantFinder(mcp=mcp))
    g.add_node("assembler", Assembler(inventory=inventory, nutrition=nutrition, runs_repo=runs_repo))

    g.add_edge(START, "vision")
    g.add_edge("vision", "recipes")
    g.add_edge("vision", "restaurants")
    g.add_edge("recipes", "assembler")
    g.add_edge("restaurants", "assembler")
    g.add_edge("assembler", END)

    if checkpointer is not None:
        return g.compile(checkpointer=checkpointer)
    return g.compile()
```

- [ ] **Step 4: Run, verify PASS**

```
cd apps/orchestrator && uv run pytest tests/unit/test_cook_or_order_graph.py -v
```
Expected: 1 passed.

- [ ] **Step 5: Commit**

```bash
git add apps/orchestrator/app/graphs/cook_or_order.py apps/orchestrator/tests/unit/test_cook_or_order_graph.py
git commit -m "feat(orchestrator): cook_or_order graph wiring (vision → ‖(recipes,restaurants) → assembler)"
```

---

## Phase 3 — Repos, services & integrations

### Task 9: RecipesRepo (recipe_cache with TTL)

**Files:**
- Create: `apps/orchestrator/app/db/repos/recipes_repo.py`
- Test: `apps/orchestrator/tests/unit/test_recipes_repo.py`

- [ ] **Step 1: Write the failing test**

Create `apps/orchestrator/tests/unit/test_recipes_repo.py`:

```python
import hashlib

import pytest

from app.db.repos.recipes_repo import RecipesRepo
from app.domain.types import RecipeBundle, RecipeIngredient, RecipeVariation


def _bundle() -> RecipeBundle:
    return RecipeBundle(dish_name="Butter Chicken", variations=[
        RecipeVariation(
            kind="classic_ghar", title="t", summary="s", time_min=1,
            instructions=["x"], ingredients=[RecipeIngredient(name="x", qty_value=1, qty_unit="x")],
        ),
    ])


@pytest.mark.asyncio
async def test_recipes_repo_set_then_get_returns_bundle(in_memory_db) -> None:
    repo = RecipesRepo(db=in_memory_db)
    await repo.set("Butter Chicken", _bundle())
    out = await repo.get("Butter Chicken")
    assert out is not None
    assert out.dish_name == "Butter Chicken"


@pytest.mark.asyncio
async def test_recipes_repo_get_normalizes_dish_name(in_memory_db) -> None:
    repo = RecipesRepo(db=in_memory_db)
    await repo.set("  Butter Chicken  ", _bundle())
    out = await repo.get("butter chicken")
    assert out is not None  # case-insensitive + strip


@pytest.mark.asyncio
async def test_recipes_repo_returns_none_when_missing(in_memory_db) -> None:
    repo = RecipesRepo(db=in_memory_db)
    assert await repo.get("Nonexistent") is None
```

If `in_memory_db` fixture doesn't exist, find or create one in `apps/orchestrator/tests/conftest.py` that returns a `mongomock_motor.AsyncMongoMockClient()` database. Look at existing repo tests for the established pattern.

- [ ] **Step 2: Run, verify FAIL**

```
cd apps/orchestrator && uv run pytest tests/unit/test_recipes_repo.py -v
```
Expected: FAIL.

- [ ] **Step 3: Implement repo**

Create `apps/orchestrator/app/db/repos/recipes_repo.py`:

```python
import hashlib
from datetime import datetime, timezone

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.domain.types import RecipeBundle


def _key(dish_name: str) -> str:
    norm = dish_name.strip().lower()
    return hashlib.sha256(norm.encode()).hexdigest()


class RecipesRepo:
    """Cache of LLM-generated RecipeBundles, keyed by sha256(normalized dish_name).
    Documents have a TTL index on `created_at` set to 24h."""

    def __init__(self, *, db: AsyncIOMotorDatabase) -> None:
        self._coll = db["recipe_cache"]

    async def get(self, dish_name: str) -> RecipeBundle | None:
        doc = await self._coll.find_one({"_id": _key(dish_name)})
        if doc is None:
            return None
        return RecipeBundle(**doc["bundle"])

    async def set(self, dish_name: str, bundle: RecipeBundle) -> None:
        await self._coll.replace_one(
            {"_id": _key(dish_name)},
            {
                "_id": _key(dish_name),
                "dish_name": dish_name.strip(),
                "bundle": bundle.model_dump(),
                "created_at": datetime.now(timezone.utc),
            },
            upsert=True,
        )
```

- [ ] **Step 4: Add the TTL index**

Modify `apps/orchestrator/app/db/indexes.py` to add (next to the existing `nutrition_cache` TTL):

```python
await db["recipe_cache"].create_index(
    "created_at", expireAfterSeconds=86400, name="recipe_cache_ttl"
)
```

- [ ] **Step 5: Run, verify PASS**

```
cd apps/orchestrator && uv run pytest tests/unit/test_recipes_repo.py -v
```
Expected: 3 passed.

- [ ] **Step 6: Commit**

```bash
git add apps/orchestrator/app/db/repos/recipes_repo.py apps/orchestrator/app/db/indexes.py apps/orchestrator/tests/unit/test_recipes_repo.py
git commit -m "feat(orchestrator): RecipesRepo with 24h TTL on recipe_cache collection"
```

### Task 10: CartsRepo (food + grocery)

**Files:**
- Create: `apps/orchestrator/app/db/repos/carts_repo.py`
- Test: `apps/orchestrator/tests/unit/test_carts_repo.py`

- [ ] **Step 1: Write the failing test**

Create `apps/orchestrator/tests/unit/test_carts_repo.py`:

```python
import pytest

from app.db.repos.carts_repo import CartsRepo
from app.domain.types import FoodCart, FoodCartLine, GroceryCart, GroceryCartLine


@pytest.mark.asyncio
async def test_food_cart_get_returns_empty_when_missing(in_memory_db) -> None:
    repo = CartsRepo(db=in_memory_db)
    cart = await repo.get_food("u1")
    assert cart.user_id == "u1"
    assert cart.lines == []
    assert cart.total_inr == 0
    assert cart.restaurant_id is None


@pytest.mark.asyncio
async def test_food_cart_save_then_get_round_trips(in_memory_db) -> None:
    repo = CartsRepo(db=in_memory_db)
    cart = FoodCart(
        user_id="u1", restaurant_id="r1",
        lines=[FoodCartLine(item_id="i1", name="Biryani", qty=1, price_inr=300)],
        total_inr=300,
    )
    await repo.save_food(cart)
    out = await repo.get_food("u1")
    assert out.restaurant_id == "r1"
    assert out.lines[0].item_id == "i1"


@pytest.mark.asyncio
async def test_grocery_cart_save_then_get_round_trips(in_memory_db) -> None:
    repo = CartsRepo(db=in_memory_db)
    cart = GroceryCart(
        user_id="u1",
        lines=[GroceryCartLine(sku_id="s1", name="Onion", qty=2, price_inr=40)],
        total_inr=80,
    )
    await repo.save_grocery(cart)
    out = await repo.get_grocery("u1")
    assert out.lines[0].sku_id == "s1"


@pytest.mark.asyncio
async def test_food_cart_clear_resets_lines_and_restaurant(in_memory_db) -> None:
    repo = CartsRepo(db=in_memory_db)
    await repo.save_food(FoodCart(
        user_id="u1", restaurant_id="r1",
        lines=[FoodCartLine(item_id="i1", name="x", qty=1, price_inr=100)],
        total_inr=100,
    ))
    await repo.clear_food("u1")
    out = await repo.get_food("u1")
    assert out.lines == []
    assert out.restaurant_id is None
```

- [ ] **Step 2: Run, verify FAIL**

```
cd apps/orchestrator && uv run pytest tests/unit/test_carts_repo.py -v
```
Expected: FAIL.

- [ ] **Step 3: Implement repo**

Create `apps/orchestrator/app/db/repos/carts_repo.py`:

```python
from motor.motor_asyncio import AsyncIOMotorDatabase

from app.domain.types import FoodCart, GroceryCart


class CartsRepo:
    """One doc per user per cart kind."""

    def __init__(self, *, db: AsyncIOMotorDatabase) -> None:
        self._food = db["food_carts"]
        self._grocery = db["grocery_carts"]

    async def get_food(self, user_id: str) -> FoodCart:
        doc = await self._food.find_one({"user_id": user_id})
        if doc is None:
            return FoodCart(user_id=user_id, restaurant_id=None, lines=[], total_inr=0)
        return FoodCart(**{k: v for k, v in doc.items() if k != "_id"})

    async def save_food(self, cart: FoodCart) -> None:
        await self._food.replace_one(
            {"user_id": cart.user_id}, cart.model_dump(), upsert=True
        )

    async def clear_food(self, user_id: str) -> None:
        await self.save_food(FoodCart(user_id=user_id, restaurant_id=None, lines=[], total_inr=0))

    async def get_grocery(self, user_id: str) -> GroceryCart:
        doc = await self._grocery.find_one({"user_id": user_id})
        if doc is None:
            return GroceryCart(user_id=user_id, lines=[], total_inr=0)
        return GroceryCart(**{k: v for k, v in doc.items() if k != "_id"})

    async def save_grocery(self, cart: GroceryCart) -> None:
        await self._grocery.replace_one(
            {"user_id": cart.user_id}, cart.model_dump(), upsert=True
        )

    async def clear_grocery(self, user_id: str) -> None:
        await self.save_grocery(GroceryCart(user_id=user_id, lines=[], total_inr=0))
```

- [ ] **Step 4: Add unique indexes**

Modify `apps/orchestrator/app/db/indexes.py`:

```python
await db["food_carts"].create_index("user_id", unique=True, name="food_carts_user_id_unique")
await db["grocery_carts"].create_index("user_id", unique=True, name="grocery_carts_user_id_unique")
```

- [ ] **Step 5: Run, verify PASS**

```
cd apps/orchestrator && uv run pytest tests/unit/test_carts_repo.py -v
```
Expected: 4 passed.

- [ ] **Step 6: Commit**

```bash
git add apps/orchestrator/app/db/repos/carts_repo.py apps/orchestrator/app/db/indexes.py apps/orchestrator/tests/unit/test_carts_repo.py
git commit -m "feat(orchestrator): CartsRepo for food_carts + grocery_carts"
```

### Task 11: RunsRepo.set_results

**Files:**
- Modify: `apps/orchestrator/app/db/repos/runs_repo.py`
- Test: existing `apps/orchestrator/tests/unit/test_runs_repo.py` (or create if absent)

- [ ] **Step 1: Write the failing test**

Add to `apps/orchestrator/tests/unit/test_runs_repo.py` (create if needed):

```python
@pytest.mark.asyncio
async def test_set_results_persists_to_run_doc(in_memory_db) -> None:
    from app.db.repos.runs_repo import RunsRepo
    repo = RunsRepo(db=in_memory_db)
    await repo.create(run_id="r1", user_id="u1", graph_type="cook_or_order")
    await repo.set_results(run_id="r1", results={"dish_name": "Biryani", "recipes": [], "restaurants": []})
    doc = await repo.get("r1")
    assert doc["results"]["dish_name"] == "Biryani"
```

- [ ] **Step 2: Run, verify FAIL**

```
cd apps/orchestrator && uv run pytest tests/unit/test_runs_repo.py -v -k set_results
```
Expected: FAIL.

- [ ] **Step 3: Implement**

Add to `apps/orchestrator/app/db/repos/runs_repo.py`:

```python
async def set_results(self, *, run_id: str, results: dict[str, Any]) -> None:
    await self._coll.update_one(
        {"_id": run_id},
        {"$set": {"results": results, "results_set_at": datetime.now(timezone.utc)}},
    )
```

- [ ] **Step 4: Run, verify PASS**

```
cd apps/orchestrator && uv run pytest tests/unit/test_runs_repo.py -v -k set_results
```
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add apps/orchestrator/app/db/repos/runs_repo.py apps/orchestrator/tests/unit/test_runs_repo.py
git commit -m "feat(orchestrator): RunsRepo.set_results for image-flow assembler output"
```

### Task 12: InventoryClient (HTTP → Go service)

**Files:**
- Create: `apps/orchestrator/app/integrations/inventory.py`
- Test: `apps/orchestrator/tests/unit/test_inventory_client.py`

- [ ] **Step 1: Write the failing test**

Create `apps/orchestrator/tests/unit/test_inventory_client.py`:

```python
import httpx
import pytest

from app.integrations.inventory import InventoryClient, PantryItem


@pytest.mark.asyncio
async def test_list_pantry_returns_typed_items() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/api/v1/pantry"
        assert request.headers.get("Authorization", "").startswith("Bearer ")
        return httpx.Response(200, json={"items": [
            {"id": "p1", "user_id": "u1", "name": "onion", "qty": 2, "unit": "kg",
             "low_stock_threshold": 1.0},
        ]})

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as http:
        client = InventoryClient(base_url="http://test", http_client=http)
        items = await client.list_pantry(user_id="u1", clerk_jwt="fake.jwt")
        assert len(items) == 1
        assert items[0].name == "onion"
        assert items[0].qty == 2
```

- [ ] **Step 2: Run, verify FAIL**

```
cd apps/orchestrator && uv run pytest tests/unit/test_inventory_client.py -v
```
Expected: FAIL.

- [ ] **Step 3: Implement**

Create `apps/orchestrator/app/integrations/inventory.py`:

```python
from typing import Any

import httpx
from pydantic import BaseModel


class PantryItem(BaseModel):
    id: str
    user_id: str
    name: str
    qty: float
    unit: str
    low_stock_threshold: float


class InventoryClient:
    def __init__(
        self, *, base_url: str, http_client: httpx.AsyncClient | None = None
    ) -> None:
        self._base = base_url.rstrip("/")
        self._http = http_client or httpx.AsyncClient(timeout=10.0)

    async def list_pantry(self, *, user_id: str, clerk_jwt: str) -> list[PantryItem]:
        r = await self._http.get(
            f"{self._base}/api/v1/pantry",
            headers={"Authorization": f"Bearer {clerk_jwt}"},
        )
        r.raise_for_status()
        body: dict[str, Any] = r.json()
        return [PantryItem(**i) for i in body.get("items", [])]
```

- [ ] **Step 4: Run, verify PASS**

```
cd apps/orchestrator && uv run pytest tests/unit/test_inventory_client.py -v
```
Expected: PASS.

- [ ] **Step 5: Wire JWT propagation**

The `Assembler` node needs the user's Clerk JWT. The simplest pattern: accept `clerk_jwt` in `OrchestratorState` (extend the TypedDict), populated by the route handler from the incoming request. Update the Assembler's `list_pantry` call to pass it through.

In `apps/orchestrator/app/graphs/state.py`, add `clerk_jwt: str` to the TypedDict.

In `apps/orchestrator/app/graphs/nodes/assembler.py`, replace:
```python
pantry = await self._inventory.list_pantry(user_id)
```
with:
```python
pantry = await self._inventory.list_pantry(
    user_id=user_id, clerk_jwt=state["clerk_jwt"]
)
```

Update the `test_assembler` tests to pass `"clerk_jwt": "fake.jwt"` in their state fixtures.

- [ ] **Step 6: Run all touched tests, verify PASS**

```
cd apps/orchestrator && uv run pytest tests/unit/test_assembler.py tests/unit/test_inventory_client.py -v
```
Expected: all green.

- [ ] **Step 7: Commit**

```bash
git add apps/orchestrator/app/integrations/inventory.py apps/orchestrator/app/graphs/state.py apps/orchestrator/app/graphs/nodes/assembler.py apps/orchestrator/tests/unit/test_inventory_client.py apps/orchestrator/tests/unit/test_assembler.py
git commit -m "feat(orchestrator): InventoryClient + clerk_jwt propagation through Assembler"
```

### Task 13: SkuResolver service (extract from procurement_agent)

**Files:**
- Create: `apps/orchestrator/app/services/__init__.py`
- Create: `apps/orchestrator/app/services/sku_resolver.py`
- Test: `apps/orchestrator/tests/unit/test_sku_resolver.py`
- Read: `apps/orchestrator/app/graphs/nodes/procurement_agent.py` (source of the logic to extract)

- [ ] **Step 1: Read existing procurement_agent**

```
cd apps/orchestrator && cat app/graphs/nodes/procurement_agent.py
```

Identify the LLM-mapping logic (prompt + chat_json call + parse). That logic is what we extract; the rest of the node (state mutation) gets dropped.

- [ ] **Step 2: Write the failing test**

Create `apps/orchestrator/tests/unit/test_sku_resolver.py`:

```python
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.domain.types import SwiggySKU
from app.services.sku_resolver import SkuResolver


@pytest.mark.asyncio
async def test_sku_resolver_picks_best_match_via_llm() -> None:
    llm = MagicMock()
    llm.chat_json = AsyncMock(return_value={"sku_id": "sku_onion_1kg", "qty": 1})
    mcp = MagicMock()
    mcp.search_products = AsyncMock(return_value=[
        SwiggySKU(id="sku_onion_1kg", name="Onion 1kg", price_inr=40,
                  category="vegetables", description="Loose onion 1 kilogram"),
        SwiggySKU(id="sku_onion_500g", name="Onion 500g", price_inr=22,
                  category="vegetables", description="Loose onion 500 grams"),
    ])
    resolver = SkuResolver(llm=llm, mcp=mcp)
    out = await resolver.resolve(ingredient_text="onion", desired_qty_value=2, qty_unit="medium")
    assert out.sku_id == "sku_onion_1kg"
    assert out.qty == 1
    mcp.search_products.assert_awaited_once_with(query="onion")


@pytest.mark.asyncio
async def test_sku_resolver_returns_none_when_no_match() -> None:
    llm = MagicMock(); llm.chat_json = AsyncMock()
    mcp = MagicMock(); mcp.search_products = AsyncMock(return_value=[])
    resolver = SkuResolver(llm=llm, mcp=mcp)
    assert await resolver.resolve(ingredient_text="unobtainium", desired_qty_value=1, qty_unit="x") is None
    llm.chat_json.assert_not_awaited()
```

- [ ] **Step 3: Run, verify FAIL**

```
cd apps/orchestrator && uv run pytest tests/unit/test_sku_resolver.py -v
```
Expected: FAIL.

- [ ] **Step 4: Implement**

Create `apps/orchestrator/app/services/__init__.py` (empty).

Create `apps/orchestrator/app/services/sku_resolver.py`:

```python
from pydantic import BaseModel

from app.llm.provider import LLMProvider
from app.mcp.client import MCPCommerceClient


class SkuResolution(BaseModel):
    sku_id: str
    qty: int


_RESOLVE_SCHEMA = {
    "type": "object",
    "properties": {
        "sku_id": {"type": "string"},
        "qty": {"type": "integer", "minimum": 1},
    },
    "required": ["sku_id", "qty"],
}


class SkuResolver:
    """Maps a recipe ingredient (free-text name + qty) to the best-fit Instamart SKU."""

    def __init__(self, *, llm: LLMProvider, mcp: MCPCommerceClient) -> None:
        self._llm = llm
        self._mcp = mcp

    async def resolve(
        self, *, ingredient_text: str, desired_qty_value: float, qty_unit: str
    ) -> SkuResolution | None:
        candidates = await self._mcp.search_products(query=ingredient_text)
        if not candidates:
            return None
        sku_lines = "\n".join(
            f"- {s.id} | {s.name} | {s.description}" for s in candidates[:10]
        )
        raw = await self._llm.chat_json(
            system=(
                "You are a grocery shopper. Pick the best-fit SKU from the candidate list "
                "for the requested ingredient and qty. Return its sku_id and the integer "
                "number of packs needed. Round up if the recipe needs more than one pack."
            ),
            user=(
                f"Ingredient: {ingredient_text}\n"
                f"Recipe needs: {desired_qty_value} {qty_unit}\n\n"
                f"Candidates:\n{sku_lines}"
            ),
            schema=_RESOLVE_SCHEMA,
        )
        return SkuResolution(**raw)
```

- [ ] **Step 5: Run, verify PASS**

```
cd apps/orchestrator && uv run pytest tests/unit/test_sku_resolver.py -v
```
Expected: 2 passed.

- [ ] **Step 6: Commit**

```bash
git add apps/orchestrator/app/services/ apps/orchestrator/tests/unit/test_sku_resolver.py
git commit -m "feat(orchestrator): SkuResolver service (extracted from procurement_agent logic)"
```

### Task 14: MacrosRemaining service

**Files:**
- Create: `apps/orchestrator/app/services/macros_remaining.py`
- Test: `apps/orchestrator/tests/unit/test_macros_remaining.py`

- [ ] **Step 1: Write the failing test**

Create `apps/orchestrator/tests/unit/test_macros_remaining.py`:

```python
from unittest.mock import AsyncMock, MagicMock
from datetime import date

import pytest

from app.domain.types import GoalsDoc, IntakeLog
from app.services.macros_remaining import MacrosRemaining


@pytest.mark.asyncio
async def test_remaining_subtracts_today_intake_from_goal() -> None:
    goals_repo = MagicMock()
    goals_repo.get = AsyncMock(return_value=GoalsDoc(
        user_id="u1", protein_g=160, calories_max=2000,
    ))
    intake_repo = MagicMock()
    intake_repo.list_for_date = AsyncMock(return_value=[
        IntakeLog(user_id="u1", date=date.today(), meal_text="dal", protein_g=30, calories=500),
        IntakeLog(user_id="u1", date=date.today(), meal_text="rice", protein_g=10, calories=300),
    ])
    svc = MacrosRemaining(goals_repo=goals_repo, intake_repo=intake_repo)
    out = await svc.compute(user_id="u1")
    assert out["remaining_calories"] == 1200
    assert out["remaining_protein_g"] == 120


@pytest.mark.asyncio
async def test_remaining_returns_zero_when_no_goals() -> None:
    goals_repo = MagicMock(); goals_repo.get = AsyncMock(return_value=None)
    intake_repo = MagicMock(); intake_repo.list_for_date = AsyncMock(return_value=[])
    svc = MacrosRemaining(goals_repo=goals_repo, intake_repo=intake_repo)
    out = await svc.compute(user_id="u1")
    assert out == {"remaining_calories": 0, "remaining_protein_g": 0}
```

- [ ] **Step 2: Run, verify FAIL**

```
cd apps/orchestrator && uv run pytest tests/unit/test_macros_remaining.py -v
```
Expected: FAIL.

- [ ] **Step 3: Implement**

Create `apps/orchestrator/app/services/macros_remaining.py`:

```python
from datetime import date

from app.db.repos.goals_repo import GoalsRepo
from app.db.repos.intake_repo import IntakeRepo


class MacrosRemaining:
    """Computes today's remaining protein and calories budget for a user."""

    def __init__(self, *, goals_repo: GoalsRepo, intake_repo: IntakeRepo) -> None:
        self._goals = goals_repo
        self._intake = intake_repo

    async def compute(self, *, user_id: str) -> dict[str, float]:
        goals = await self._goals.get(user_id)
        if goals is None:
            return {"remaining_calories": 0, "remaining_protein_g": 0}
        today = await self._intake.list_for_date(user_id=user_id, day=date.today())
        eaten_p = sum(i.protein_g for i in today)
        eaten_c = sum(i.calories for i in today)
        return {
            "remaining_calories": max(0, goals.calories_max - eaten_c),
            "remaining_protein_g": max(0, goals.protein_g - eaten_p),
        }
```

- [ ] **Step 4: Run, verify PASS**

```
cd apps/orchestrator && uv run pytest tests/unit/test_macros_remaining.py -v
```
Expected: 2 passed.

- [ ] **Step 5: Commit**

```bash
git add apps/orchestrator/app/services/macros_remaining.py apps/orchestrator/tests/unit/test_macros_remaining.py
git commit -m "feat(orchestrator): MacrosRemaining service for /api/v1/macros/remaining"
```

---

## Phase 4 — SSE & route handlers

### Task 15: SSEBus user-channel extension

**Files:**
- Modify: `apps/orchestrator/app/core/sse.py`
- Modify: `apps/orchestrator/tests/unit/test_sse.py` (or create)

- [ ] **Step 1: Read current SSEBus**

```
cd apps/orchestrator && cat app/core/sse.py
```

- [ ] **Step 2: Write the failing test**

Add to `apps/orchestrator/tests/unit/test_sse.py` (create if needed):

```python
import asyncio

import pytest

from app.core.sse import SSEBus


@pytest.mark.asyncio
async def test_subscribe_user_receives_published_message() -> None:
    bus = SSEBus()
    queue = bus.subscribe_user("u1")
    await bus.publish_user("u1", {"type": "cart_updated", "cart_kind": "food", "count": 1})
    msg = await asyncio.wait_for(queue.get(), timeout=1.0)
    assert msg["type"] == "cart_updated"


@pytest.mark.asyncio
async def test_publish_user_does_not_leak_to_run_subscribers() -> None:
    bus = SSEBus()
    run_q = bus.subscribe("run-1")
    bus.subscribe_user("u1")
    await bus.publish_user("u1", {"type": "x"})
    with pytest.raises(asyncio.TimeoutError):
        await asyncio.wait_for(run_q.get(), timeout=0.1)
```

- [ ] **Step 3: Run, verify FAIL**

```
cd apps/orchestrator && uv run pytest tests/unit/test_sse.py -v -k user
```
Expected: FAIL.

- [ ] **Step 4: Implement**

In `apps/orchestrator/app/core/sse.py`, mirror the existing run-subscriber pattern. If existing code has `_subs: dict[str, list[asyncio.Queue]]`, add a parallel `_user_subs: dict[str, list[asyncio.Queue]]` and methods:

```python
def subscribe_user(self, user_id: str) -> asyncio.Queue:
    q: asyncio.Queue = asyncio.Queue(maxsize=128)
    self._user_subs.setdefault(user_id, []).append(q)
    return q

def unsubscribe_user(self, user_id: str, q: asyncio.Queue) -> None:
    if user_id in self._user_subs:
        try:
            self._user_subs[user_id].remove(q)
        except ValueError:
            pass

async def publish_user(self, user_id: str, message: dict[str, Any]) -> None:
    for q in list(self._user_subs.get(user_id, [])):
        try:
            q.put_nowait(message)
        except asyncio.QueueFull:
            # drop slow consumers
            pass
```

Initialize `self._user_subs = {}` in `__init__`.

- [ ] **Step 5: Run, verify PASS**

```
cd apps/orchestrator && uv run pytest tests/unit/test_sse.py -v
```
Expected: all green.

- [ ] **Step 6: Commit**

```bash
git add apps/orchestrator/app/core/sse.py apps/orchestrator/tests/unit/test_sse.py
git commit -m "feat(orchestrator): SSEBus.subscribe_user / publish_user for cross-run events"
```

### Task 16: Emit cooking_state events from sync._drive

**Files:**
- Modify: `apps/orchestrator/app/routes/sync.py`

The current `_drive` publishes `{"type": "node", ...}` events. We add `{"type": "cooking_state", ...}` based on which node fired. The mapping is in spec §4.

- [ ] **Step 1: Add the mapping + emission logic**

In `apps/orchestrator/app/routes/sync.py`, define near the top:

```python
_COOKING_STATE_BY_NODE: dict[str, dict[str, Any]] = {
    # cook_or_order graph
    "vision":      {"label": "Tasting the picture", "step": 1, "of": 3},
    "recipes":     {"label": "Cooking up options",  "step": 2, "of": 3},
    "restaurants": {"label": "Cooking up options",  "step": 2, "of": 3},
    "assembler":   {"label": "Plating up",          "step": 3, "of": 3},
    # daily_sync graph
    "intake_assessor":     {"label": "Reading your goals", "step": 1, "of": 3},
    "meal_fetcher":        {"label": "Cooking up options",  "step": 2, "of": 3},
    "nutrition_validator": {"label": "Cooking up options",  "step": 2, "of": 3},
    "recommender":         {"label": "Plating up",          "step": 3, "of": 3},
}
```

In the `_drive` function's `mode == "updates"` branch, replace the existing node-event emission:

```python
elif mode == "updates":
    for node in payload:
        cooking = _COOKING_STATE_BY_NODE.get(node)
        if cooking is not None:
            await sse_bus.publish(run_id, {"type": "cooking_state", **cooking})
        # Keep node event for back-compat / debugging during the transition:
        await sse_bus.publish(run_id, {"type": "node", "node": node, "status": "done"})
```

When the graph finishes successfully and (for `cook_or_order`) `state["graph_type"] == "cook_or_order"`, emit `{"type": "ready"}` after the loop. The existing path for `awaiting_hitl` / `done` for daily_sync stays.

Concretely, after the `async for` loop:

```python
if not awaiting_hitl_emitted and not error_emitted:
    final_graph_type = initial.get("graph_type")
    if final_graph_type == "cook_or_order":
        await sse_bus.publish(run_id, {"type": "ready"})
    else:
        await sse_bus.publish(run_id, {"type": "done"})
```

- [ ] **Step 2: Add a test for the cooking-state emission**

Create / extend `apps/orchestrator/tests/unit/test_sync_routes.py`:

```python
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.routes.sync import _drive


class _FakeGraph:
    def __init__(self, events: list[tuple[str, object]]) -> None:
        self._events = events

    async def astream(self, initial, config, stream_mode):
        for ev in self._events:
            yield ev


@pytest.mark.asyncio
async def test_drive_emits_cooking_state_per_node(monkeypatch) -> None:
    published: list[dict] = []
    bus = MagicMock()
    bus.publish = AsyncMock(side_effect=lambda rid, msg: published.append(msg))

    monkeypatch.setattr("app.routes.sync.sse_bus", bus)
    runs_repo = MagicMock(); runs_repo.set_status = AsyncMock()
    monkeypatch.setattr("app.routes.sync.runs_repo", lambda: runs_repo)

    graph = _FakeGraph([
        ("updates", {"vision": {}}),
        ("updates", {"recipes": {}}),
        ("updates", {"restaurants": {}}),
        ("updates", {"assembler": {}}),
    ])
    await _drive(graph=graph, run_id="r1", initial={"graph_type": "cook_or_order"})

    cooking = [m for m in published if m.get("type") == "cooking_state"]
    assert [m["label"] for m in cooking] == [
        "Tasting the picture", "Cooking up options", "Cooking up options", "Plating up",
    ]
    assert any(m.get("type") == "ready" for m in published)
```

- [ ] **Step 3: Run, verify PASS**

```
cd apps/orchestrator && uv run pytest tests/unit/test_sync_routes.py -v
```
Expected: PASS.

- [ ] **Step 4: Commit**

```bash
git add apps/orchestrator/app/routes/sync.py apps/orchestrator/tests/unit/
git commit -m "feat(orchestrator): emit cooking_state events from _drive"
```

### Task 17: POST /api/v1/image-flow + GET /api/v1/sync/{run_id}/results

**Files:**
- Create: `apps/orchestrator/app/routes/image_flow.py`
- Modify: `apps/orchestrator/app/main.py`
- Test: `apps/orchestrator/tests/unit/test_image_flow_routes.py`

- [ ] **Step 1: Write the failing test**

Create `apps/orchestrator/tests/unit/test_image_flow_routes.py`. Use the existing FastAPI TestClient pattern from this repo's other route tests:

```python
import base64

import pytest
from fastapi.testclient import TestClient


def _make_jpeg() -> bytes:
    return b"\xff\xd8\xff" + b"\x00" * 100


def test_post_image_flow_creates_run_and_returns_run_id(client: TestClient, auth_headers) -> None:
    body = {"image_b64": base64.b64encode(_make_jpeg()).decode(), "mime_type": "image/jpeg"}
    r = client.post("/api/v1/image-flow", json=body, headers=auth_headers)
    assert r.status_code == 200
    assert "run_id" in r.json()


def test_get_results_returns_404_when_not_ready(client: TestClient, auth_headers) -> None:
    r = client.get("/api/v1/sync/nonexistent/results", headers=auth_headers)
    assert r.status_code == 404


def test_get_results_returns_assembled_state(client: TestClient, auth_headers, runs_repo) -> None:
    # seed a run with results
    import asyncio
    asyncio.get_event_loop().run_until_complete(runs_repo.create(
        run_id="r1", user_id="u1", graph_type="cook_or_order"
    ))
    asyncio.get_event_loop().run_until_complete(runs_repo.set_results(
        run_id="r1", results={"dish_name": "Biryani", "recipes": [], "restaurants": []}
    ))
    r = client.get("/api/v1/sync/r1/results", headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["dish_name"] == "Biryani"
```

(Adapt fixture names to match this repo's existing conftest.)

- [ ] **Step 2: Run, verify FAIL**

```
cd apps/orchestrator && uv run pytest tests/unit/test_image_flow_routes.py -v
```
Expected: FAIL.

- [ ] **Step 3: Implement the route**

Create `apps/orchestrator/app/routes/image_flow.py`:

```python
import asyncio
import base64
import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.core.deps import (
    CurrentUser, get_checkpointer, get_inventory_client, get_llm,
    get_mcp_client, get_recipes_repo, get_runs_repo, get_sse_bus,
)
from app.graphs.cook_or_order import build_cook_or_order_graph
from app.routes.sync import _drive

router = APIRouter(prefix="/api/v1", tags=["image-flow"])


class ImageFlowRequest(BaseModel):
    image_b64: str
    mime_type: str = "image/jpeg"


class ImageFlowResponse(BaseModel):
    run_id: str


@router.post("/image-flow", response_model=ImageFlowResponse)
async def start_image_flow(
    body: ImageFlowRequest,
    user: Annotated[CurrentUser, Depends()],
    llm=Depends(get_llm),
    mcp=Depends(get_mcp_client),
    recipes=Depends(get_recipes_repo),
    inventory=Depends(get_inventory_client),
    nutrition=Depends(get_nutrition_estimator),
    runs_repo=Depends(get_runs_repo),
    checkpointer=Depends(get_checkpointer),
    sse_bus=Depends(get_sse_bus),
) -> ImageFlowResponse:
    image_bytes = base64.b64decode(body.image_b64)
    run_id = str(uuid.uuid4())
    await runs_repo.create(run_id=run_id, user_id=user.id, graph_type="cook_or_order")
    graph = build_cook_or_order_graph(
        llm=llm, mcp=mcp, recipes_repo=recipes, inventory=inventory,
        nutrition=nutrition, runs_repo=runs_repo, checkpointer=checkpointer,
    )
    initial = {
        "user_id": user.id,
        "run_id": run_id,
        "graph_type": "cook_or_order",
        "image_bytes": image_bytes,
        "clerk_jwt": user.jwt,
    }
    asyncio.create_task(_drive(graph=graph, run_id=run_id, initial=initial))
    return ImageFlowResponse(run_id=run_id)


@router.get("/sync/{run_id}/results")
async def get_results(
    run_id: str,
    user: Annotated[CurrentUser, Depends()],
    runs_repo=Depends(get_runs_repo),
):
    doc = await runs_repo.get(run_id)
    if doc is None or doc.get("user_id") != user.id:
        raise HTTPException(status_code=404, detail="run not found")
    results = doc.get("results")
    if results is None:
        raise HTTPException(status_code=404, detail="run not ready")
    return results
```

- [ ] **Step 4: Wire deps**

In `apps/orchestrator/app/core/deps.py`, add `get_recipes_repo`, `get_inventory_client`, and `get_nutrition_estimator` (constructed from settings + existing `nutrition_cache` repo) following the existing pattern. Ensure `CurrentUser` exposes `.jwt` (the raw bearer token); if not, extend the auth dependency to capture and forward it.

- [ ] **Step 5: Register the router**

In `apps/orchestrator/app/main.py`, add:

```python
from app.routes import image_flow
app.include_router(image_flow.router)
```

- [ ] **Step 6: Run, verify PASS**

```
cd apps/orchestrator && uv run pytest tests/unit/test_image_flow_routes.py -v
```
Expected: 3 passed.

- [ ] **Step 7: Commit**

```bash
git add apps/orchestrator/app/routes/image_flow.py apps/orchestrator/app/core/deps.py apps/orchestrator/app/main.py apps/orchestrator/tests/unit/test_image_flow_routes.py
git commit -m "feat(orchestrator): POST /image-flow + GET /sync/{id}/results endpoints"
```

### Task 18: Cart routes — food

**Files:**
- Create: `apps/orchestrator/app/routes/carts.py`
- Test: `apps/orchestrator/tests/unit/test_carts_routes.py`

- [ ] **Step 1: Write the failing test**

Create `apps/orchestrator/tests/unit/test_carts_routes.py`:

```python
def test_food_add_creates_cart(client, auth_headers) -> None:
    r = client.post("/api/v1/cart/food/add", headers=auth_headers, json={
        "run_id": "r1", "restaurant_id": "rest_1", "item_id": "i1", "qty": 1,
    })
    assert r.status_code == 200


def test_food_add_rejects_second_restaurant_without_force(client, auth_headers) -> None:
    client.post("/api/v1/cart/food/add", headers=auth_headers, json={
        "run_id": "r1", "restaurant_id": "rest_1", "item_id": "i1", "qty": 1,
    })
    r = client.post("/api/v1/cart/food/add", headers=auth_headers, json={
        "run_id": "r1", "restaurant_id": "rest_2", "item_id": "i9", "qty": 1,
    })
    assert r.status_code == 409
    assert r.json()["detail"]["code"] == "different_restaurant"


def test_food_add_force_clears_old_lines(client, auth_headers) -> None:
    client.post("/api/v1/cart/food/add", headers=auth_headers, json={
        "run_id": "r1", "restaurant_id": "rest_1", "item_id": "i1", "qty": 1,
    })
    r = client.post("/api/v1/cart/food/add", headers=auth_headers, json={
        "run_id": "r1", "restaurant_id": "rest_2", "item_id": "i9", "qty": 1,
        "force_clear": True,
    })
    assert r.status_code == 200
    cart = client.get("/api/v1/cart/food", headers=auth_headers).json()
    assert cart["restaurant_id"] == "rest_2"
    assert len(cart["lines"]) == 1


def test_food_add_rejects_when_total_exceeds_1000(client, auth_headers, mcp_with_expensive_item) -> None:
    # mcp_with_expensive_item fixture returns a menu item priced ₹600
    client.post("/api/v1/cart/food/add", headers=auth_headers, json={
        "run_id": "r1", "restaurant_id": "rest_1", "item_id": "expensive", "qty": 1,
    })
    r = client.post("/api/v1/cart/food/add", headers=auth_headers, json={
        "run_id": "r1", "restaurant_id": "rest_1", "item_id": "expensive", "qty": 1,
    })
    assert r.status_code == 409
    assert r.json()["detail"]["code"] == "cart_total_exceeded"
```

- [ ] **Step 2: Run, verify FAIL**

```
cd apps/orchestrator && uv run pytest tests/unit/test_carts_routes.py -v
```
Expected: FAIL.

- [ ] **Step 3: Implement the food cart routes**

Create `apps/orchestrator/app/routes/carts.py`:

```python
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.core.deps import CurrentUser, get_carts_repo, get_mcp_client, get_runs_repo, get_sse_bus
from app.domain.types import FoodCart, FoodCartLine

router = APIRouter(prefix="/api/v1/cart", tags=["carts"])

FOOD_CART_MAX_INR = 1000


class AddFoodLineRequest(BaseModel):
    run_id: str | None = None
    restaurant_id: str
    item_id: str
    qty: int = 1
    force_clear: bool = False


@router.post("/food/add", response_model=FoodCart)
async def add_food_line(
    body: AddFoodLineRequest,
    user: Annotated[CurrentUser, Depends()],
    repo=Depends(get_carts_repo),
    mcp=Depends(get_mcp_client),
    sse_bus=Depends(get_sse_bus),
) -> FoodCart:
    cart = await repo.get_food(user.id)
    if cart.lines and cart.restaurant_id != body.restaurant_id:
        if not body.force_clear:
            raise HTTPException(status_code=409, detail={
                "code": "different_restaurant",
                "current_restaurant_id": cart.restaurant_id,
            })
        cart = FoodCart(user_id=user.id, restaurant_id=None, lines=[], total_inr=0)

    menu = await mcp.list_menu(body.restaurant_id)
    item = next((m for m in menu if m.id == body.item_id), None)
    if item is None:
        raise HTTPException(status_code=404, detail="menu item not found")

    new_total = cart.total_inr + (item.price_inr * body.qty)
    if new_total > FOOD_CART_MAX_INR:
        raise HTTPException(status_code=409, detail={
            "code": "cart_total_exceeded", "max_inr": FOOD_CART_MAX_INR,
        })

    existing = next((l for l in cart.lines if l.item_id == body.item_id), None)
    if existing is None:
        cart.lines.append(FoodCartLine(
            item_id=body.item_id, name=item.name, qty=body.qty, price_inr=item.price_inr,
        ))
    else:
        existing.qty += body.qty
    cart.restaurant_id = body.restaurant_id
    cart.total_inr = new_total
    await repo.save_food(cart)
    await sse_bus.publish_user(user.id, {
        "type": "cart_updated", "cart_kind": "food",
        "count": sum(l.qty for l in cart.lines), "total_inr": cart.total_inr,
    })
    return cart


class RemoveFoodLineRequest(BaseModel):
    item_id: str
    qty: int | None = None  # None = remove all


@router.post("/food/remove", response_model=FoodCart)
async def remove_food_line(
    body: RemoveFoodLineRequest,
    user: Annotated[CurrentUser, Depends()],
    repo=Depends(get_carts_repo),
    sse_bus=Depends(get_sse_bus),
) -> FoodCart:
    cart = await repo.get_food(user.id)
    line = next((l for l in cart.lines if l.item_id == body.item_id), None)
    if line is None:
        return cart
    if body.qty is None or line.qty <= body.qty:
        cart.lines = [l for l in cart.lines if l.item_id != body.item_id]
    else:
        line.qty -= body.qty
    cart.total_inr = sum(l.qty * l.price_inr for l in cart.lines)
    if not cart.lines:
        cart.restaurant_id = None
    await repo.save_food(cart)
    await sse_bus.publish_user(user.id, {
        "type": "cart_updated", "cart_kind": "food",
        "count": sum(l.qty for l in cart.lines), "total_inr": cart.total_inr,
    })
    return cart


@router.get("/food", response_model=FoodCart)
async def get_food(
    user: Annotated[CurrentUser, Depends()],
    repo=Depends(get_carts_repo),
) -> FoodCart:
    return await repo.get_food(user.id)
```

- [ ] **Step 4: Wire deps + register router**

Add `get_carts_repo` to `apps/orchestrator/app/core/deps.py` (mirroring existing repo deps).

In `apps/orchestrator/app/main.py`:

```python
from app.routes import carts
app.include_router(carts.router)
```

- [ ] **Step 5: Run, verify PASS**

```
cd apps/orchestrator && uv run pytest tests/unit/test_carts_routes.py -v -k food
```
Expected: 4 passed.

- [ ] **Step 6: Commit**

```bash
git add apps/orchestrator/app/routes/carts.py apps/orchestrator/app/core/deps.py apps/orchestrator/app/main.py apps/orchestrator/tests/unit/test_carts_routes.py
git commit -m "feat(orchestrator): food cart routes (add/remove/get) with restaurant + ₹1000 constraints"
```

### Task 19: Cart routes — grocery (uses SkuResolver)

**Files:**
- Modify: `apps/orchestrator/app/routes/carts.py`
- Modify: `apps/orchestrator/tests/unit/test_carts_routes.py`

- [ ] **Step 1: Write the failing test**

Append to `apps/orchestrator/tests/unit/test_carts_routes.py`:

```python
def test_grocery_add_resolves_sku_and_increments(client, auth_headers, sku_resolver_mock) -> None:
    # sku_resolver_mock returns SkuResolution(sku_id="sku_onion_1kg", qty=1) for "onion"
    r = client.post("/api/v1/cart/grocery/add", headers=auth_headers, json={
        "ingredient_text": "onion", "qty_value": 2, "qty_unit": "medium",
    })
    assert r.status_code == 200
    cart = client.get("/api/v1/cart/grocery", headers=auth_headers).json()
    assert any(l["sku_id"] == "sku_onion_1kg" for l in cart["lines"])


def test_grocery_add_returns_404_when_no_sku_match(client, auth_headers, sku_resolver_no_match) -> None:
    r = client.post("/api/v1/cart/grocery/add", headers=auth_headers, json={
        "ingredient_text": "unobtainium", "qty_value": 1, "qty_unit": "x",
    })
    assert r.status_code == 404


def test_grocery_add_all_missing_bulk_adds(client, auth_headers, sku_resolver_mock, runs_with_recipe) -> None:
    # runs_with_recipe seeds a run whose results.recipes[0] has 3 ingredients (one in pantry)
    r = client.post("/api/v1/cart/grocery/add-all-missing", headers=auth_headers, json={
        "run_id": "r_with_recipe", "recipe_kind": "classic_ghar",
    })
    assert r.status_code == 200
    cart = client.get("/api/v1/cart/grocery", headers=auth_headers).json()
    assert len(cart["lines"]) == 2  # only 2 missing
```

- [ ] **Step 2: Run, verify FAIL**

```
cd apps/orchestrator && uv run pytest tests/unit/test_carts_routes.py -v -k grocery
```
Expected: FAIL.

- [ ] **Step 3: Implement grocery routes**

Append to `apps/orchestrator/app/routes/carts.py`:

```python
from app.core.deps import get_sku_resolver
from app.domain.types import GroceryCart, GroceryCartLine
from app.services.sku_resolver import SkuResolver


class AddGroceryLineRequest(BaseModel):
    ingredient_text: str
    qty_value: float
    qty_unit: str
    source_recipe_id: str | None = None


@router.post("/grocery/add", response_model=GroceryCart)
async def add_grocery_line(
    body: AddGroceryLineRequest,
    user: Annotated[CurrentUser, Depends()],
    repo=Depends(get_carts_repo),
    resolver: SkuResolver = Depends(get_sku_resolver),
    mcp=Depends(get_mcp_client),
    sse_bus=Depends(get_sse_bus),
) -> GroceryCart:
    resolution = await resolver.resolve(
        ingredient_text=body.ingredient_text,
        desired_qty_value=body.qty_value,
        qty_unit=body.qty_unit,
    )
    if resolution is None:
        raise HTTPException(status_code=404, detail="no SKU matches this ingredient")
    skus = await mcp.search_products(query=body.ingredient_text)
    sku = next((s for s in skus if s.id == resolution.sku_id), None)
    if sku is None:
        raise HTTPException(status_code=502, detail="resolver returned unknown sku_id")

    cart = await repo.get_grocery(user.id)
    line = next((l for l in cart.lines if l.sku_id == sku.id), None)
    if line is None:
        cart.lines.append(GroceryCartLine(
            sku_id=sku.id, name=sku.name, qty=resolution.qty,
            price_inr=sku.price_inr, source_recipe_id=body.source_recipe_id,
        ))
    else:
        line.qty += resolution.qty
    cart.total_inr = sum(l.qty * l.price_inr for l in cart.lines)
    await repo.save_grocery(cart)
    await sse_bus.publish_user(user.id, {
        "type": "cart_updated", "cart_kind": "grocery",
        "count": sum(l.qty for l in cart.lines), "total_inr": cart.total_inr,
    })
    return cart


class RemoveGroceryLineRequest(BaseModel):
    sku_id: str
    qty: int | None = None


@router.post("/grocery/remove", response_model=GroceryCart)
async def remove_grocery_line(
    body: RemoveGroceryLineRequest,
    user: Annotated[CurrentUser, Depends()],
    repo=Depends(get_carts_repo),
    sse_bus=Depends(get_sse_bus),
) -> GroceryCart:
    cart = await repo.get_grocery(user.id)
    line = next((l for l in cart.lines if l.sku_id == body.sku_id), None)
    if line is None:
        return cart
    if body.qty is None or line.qty <= body.qty:
        cart.lines = [l for l in cart.lines if l.sku_id != body.sku_id]
    else:
        line.qty -= body.qty
    cart.total_inr = sum(l.qty * l.price_inr for l in cart.lines)
    await repo.save_grocery(cart)
    await sse_bus.publish_user(user.id, {
        "type": "cart_updated", "cart_kind": "grocery",
        "count": sum(l.qty for l in cart.lines), "total_inr": cart.total_inr,
    })
    return cart


@router.get("/grocery", response_model=GroceryCart)
async def get_grocery(
    user: Annotated[CurrentUser, Depends()],
    repo=Depends(get_carts_repo),
) -> GroceryCart:
    return await repo.get_grocery(user.id)


class AddAllMissingRequest(BaseModel):
    run_id: str
    recipe_kind: str  # one of RecipeKind enum values


@router.post("/grocery/add-all-missing", response_model=GroceryCart)
async def add_all_missing(
    body: AddAllMissingRequest,
    user: Annotated[CurrentUser, Depends()],
    runs_repo=Depends(get_runs_repo),
    repo=Depends(get_carts_repo),
    resolver: SkuResolver = Depends(get_sku_resolver),
    mcp=Depends(get_mcp_client),
    sse_bus=Depends(get_sse_bus),
) -> GroceryCart:
    doc = await runs_repo.get(body.run_id)
    if doc is None or doc.get("user_id") != user.id:
        raise HTTPException(status_code=404, detail="run not found")
    results = doc.get("results") or {}
    recipe = next(
        (r for r in results.get("recipes", []) if r["kind"] == body.recipe_kind),
        None,
    )
    if recipe is None:
        raise HTTPException(status_code=404, detail="recipe kind not in this run")
    cart = await repo.get_grocery(user.id)
    for ing in recipe["ingredients"]:
        if ing.get("in_pantry"):
            continue
        resolution = await resolver.resolve(
            ingredient_text=ing["name"],
            desired_qty_value=ing["qty_value"],
            qty_unit=ing["qty_unit"],
        )
        if resolution is None:
            continue
        skus = await mcp.search_products(query=ing["name"])
        sku = next((s for s in skus if s.id == resolution.sku_id), None)
        if sku is None:
            continue
        line = next((l for l in cart.lines if l.sku_id == sku.id), None)
        if line is None:
            cart.lines.append(GroceryCartLine(
                sku_id=sku.id, name=sku.name, qty=resolution.qty,
                price_inr=sku.price_inr, source_recipe_id=body.run_id,
            ))
        else:
            line.qty += resolution.qty
    cart.total_inr = sum(l.qty * l.price_inr for l in cart.lines)
    await repo.save_grocery(cart)
    await sse_bus.publish_user(user.id, {
        "type": "cart_updated", "cart_kind": "grocery",
        "count": sum(l.qty for l in cart.lines), "total_inr": cart.total_inr,
    })
    return cart
```

- [ ] **Step 4: Wire `get_sku_resolver` dep**

In `apps/orchestrator/app/core/deps.py`:

```python
def get_sku_resolver(
    llm=Depends(get_llm), mcp=Depends(get_mcp_client),
) -> SkuResolver:
    return SkuResolver(llm=llm, mcp=mcp)
```

- [ ] **Step 5: Run, verify PASS**

```
cd apps/orchestrator && uv run pytest tests/unit/test_carts_routes.py -v
```
Expected: all green.

- [ ] **Step 6: Commit**

```bash
git add apps/orchestrator/app/routes/carts.py apps/orchestrator/app/core/deps.py apps/orchestrator/tests/unit/test_carts_routes.py
git commit -m "feat(orchestrator): grocery cart routes + add-all-missing bulk endpoint"
```

### Task 20: Cart checkout endpoints (HITL trigger, no graph)

**Files:**
- Modify: `apps/orchestrator/app/routes/carts.py`
- Modify: `apps/orchestrator/app/routes/proposed_orders.py`
- Modify: `apps/orchestrator/tests/unit/test_carts_routes.py`

- [ ] **Step 1: Write the failing test**

Append to `apps/orchestrator/tests/unit/test_carts_routes.py`:

```python
def test_food_checkout_creates_proposed_order_and_clears_cart(client, auth_headers, primed_food_cart) -> None:
    r = client.post("/api/v1/cart/food/checkout", headers=auth_headers)
    assert r.status_code == 200
    assert "proposed_order_id" in r.json()
    cart = client.get("/api/v1/cart/food", headers=auth_headers).json()
    assert cart["lines"] == []


def test_grocery_checkout_creates_proposed_order(client, auth_headers, primed_grocery_cart) -> None:
    r = client.post("/api/v1/cart/grocery/checkout", headers=auth_headers)
    assert r.status_code == 200
    assert "proposed_order_id" in r.json()


def test_approve_proposed_order_places_order_via_mcp(client, auth_headers, primed_proposed_order) -> None:
    r = client.post(
        f"/api/v1/proposed-orders/{primed_proposed_order}/approve",
        headers=auth_headers,
    )
    assert r.status_code == 200
    assert r.json()["status"] == "placed"
```

- [ ] **Step 2: Run, verify FAIL**

```
cd apps/orchestrator && uv run pytest tests/unit/test_carts_routes.py -v -k checkout
```
Expected: FAIL.

- [ ] **Step 3: Implement checkout endpoints**

Append to `apps/orchestrator/app/routes/carts.py`:

```python
from uuid import uuid4
from app.core.deps import get_proposed_orders_repo


class CheckoutResponse(BaseModel):
    proposed_order_id: str


@router.post("/food/checkout", response_model=CheckoutResponse)
async def checkout_food(
    user: Annotated[CurrentUser, Depends()],
    repo=Depends(get_carts_repo),
    proposed=Depends(get_proposed_orders_repo),
    sse_bus=Depends(get_sse_bus),
) -> CheckoutResponse:
    cart = await repo.get_food(user.id)
    if not cart.lines:
        raise HTTPException(status_code=400, detail="cart is empty")
    pid = str(uuid4())
    await proposed.create(
        proposed_order_id=pid,
        user_id=user.id,
        kind="food",
        payload={
            "restaurant_id": cart.restaurant_id,
            "lines": [l.model_dump() for l in cart.lines],
            "total_inr": cart.total_inr,
        },
    )
    await repo.clear_food(user.id)
    await sse_bus.publish_user(user.id, {
        "type": "awaiting_hitl", "proposed_order_id": pid, "kind": "food",
    })
    return CheckoutResponse(proposed_order_id=pid)


@router.post("/grocery/checkout", response_model=CheckoutResponse)
async def checkout_grocery(
    user: Annotated[CurrentUser, Depends()],
    repo=Depends(get_carts_repo),
    proposed=Depends(get_proposed_orders_repo),
    sse_bus=Depends(get_sse_bus),
) -> CheckoutResponse:
    cart = await repo.get_grocery(user.id)
    if not cart.lines:
        raise HTTPException(status_code=400, detail="cart is empty")
    pid = str(uuid4())
    await proposed.create(
        proposed_order_id=pid,
        user_id=user.id,
        kind="grocery",
        payload={
            "lines": [l.model_dump() for l in cart.lines],
            "total_inr": cart.total_inr,
        },
    )
    await repo.clear_grocery(user.id)
    await sse_bus.publish_user(user.id, {
        "type": "awaiting_hitl", "proposed_order_id": pid, "kind": "grocery",
    })
    return CheckoutResponse(proposed_order_id=pid)
```

- [ ] **Step 4: Generalize ProposedOrdersRepo**

Read `apps/orchestrator/app/db/repos/proposed_orders_repo.py` and ensure it supports a `kind` field (`"food"` or `"grocery"`). Add `kind` to the `create()` method signature and to the schema. If it currently hardcodes for daily-sync, make it polymorphic.

- [ ] **Step 5: Update /proposed-orders/{id}/approve to handle both kinds**

Modify `apps/orchestrator/app/routes/proposed_orders.py`. The approve handler should:

1. Load the proposed_order doc.
2. If `kind == "food"`: call `mcp.update_food_cart(restaurant_id, items)` then `mcp.place_food_order()`.
3. If `kind == "grocery"`: call `mcp.update_cart(items)` then `mcp.checkout()`.
4. Persist the resulting `order_id`, mark proposed_order as `status="placed"`.
5. Publish `{"type": "order_placed", "order_id": ..., "kind": ...}` on user channel.

```python
@router.post("/proposed-orders/{pid}/approve")
async def approve(
    pid: str,
    user: Annotated[CurrentUser, Depends()],
    proposed=Depends(get_proposed_orders_repo),
    mcp=Depends(get_mcp_client),
    sse_bus=Depends(get_sse_bus),
):
    doc = await proposed.get(pid)
    if doc is None or doc["user_id"] != user.id:
        raise HTTPException(status_code=404, detail="proposed order not found")
    if doc.get("status") == "placed":
        return {"status": "placed", "order_id": doc.get("order_id")}

    if doc["kind"] == "food":
        await mcp.update_food_cart(
            restaurant_id=doc["payload"]["restaurant_id"],
            items=[{"item_id": l["item_id"], "quantity": l["qty"]} for l in doc["payload"]["lines"]],
        )
        result = await mcp.place_food_order(payment_method="COD")
    elif doc["kind"] == "grocery":
        await mcp.update_cart(
            items=[{"sku_id": l["sku_id"], "quantity": l["qty"]} for l in doc["payload"]["lines"]],
        )
        result = await mcp.checkout(payment_method="COD")
    else:
        raise HTTPException(status_code=400, detail=f"unknown kind {doc['kind']!r}")

    order_id = result.get("order_id") if isinstance(result, dict) else getattr(result, "order_id", None)
    await proposed.mark_placed(pid, order_id=order_id)
    await sse_bus.publish_user(user.id, {
        "type": "order_placed", "order_id": order_id, "kind": doc["kind"],
    })
    return {"status": "placed", "order_id": order_id}
```

If `MCPCommerceClient` doesn't yet have `update_food_cart` / `place_food_order` / `update_cart` / `checkout` methods, add them to the Protocol and implement on `MockMCPClient` (return fake order IDs from a counter).

- [ ] **Step 6: Run all touched tests**

```
cd apps/orchestrator && uv run pytest tests/unit/test_carts_routes.py tests/unit/test_proposed_orders.py -v
```
Expected: all green.

- [ ] **Step 7: Commit**

```bash
git add apps/orchestrator/app/routes/carts.py apps/orchestrator/app/routes/proposed_orders.py apps/orchestrator/app/db/repos/proposed_orders_repo.py apps/orchestrator/app/mcp/ apps/orchestrator/tests/unit/
git commit -m "feat(orchestrator): cart checkout → proposed_order → approve → MCP order placement"
```

### Task 21: User-channel SSE route

**Files:**
- Create: `apps/orchestrator/app/routes/users_events.py`
- Modify: `apps/orchestrator/app/main.py`
- Test: `apps/orchestrator/tests/unit/test_users_events_routes.py`

- [ ] **Step 1: Write the failing test**

Create `apps/orchestrator/tests/unit/test_users_events_routes.py`:

```python
import asyncio
import json

import httpx
import pytest

from app.main import app


@pytest.mark.asyncio
async def test_user_events_streams_published_messages(auth_headers, sse_bus, monkeypatch) -> None:
    monkeypatch.setattr("app.routes.users_events.get_sse_bus", lambda: sse_bus)

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        async with client.stream(
            "GET", "/api/v1/users/me/events", headers=auth_headers, timeout=5.0
        ) as response:
            assert response.status_code == 200

            async def publish_after():
                await asyncio.sleep(0.2)
                await sse_bus.publish_user("u1", {
                    "type": "cart_updated", "cart_kind": "food",
                    "count": 2, "total_inr": 480,
                })
            asyncio.create_task(publish_after())

            received: dict | None = None
            async for line in response.aiter_lines():
                if line.startswith("data: ") and line.strip() != "data:":
                    received = json.loads(line[len("data: "):])
                    break
            assert received is not None
            assert received["type"] == "cart_updated"
            assert received["count"] == 2
```

(Adapt `auth_headers` and `sse_bus` fixtures to match this repo's conftest. The `auth_headers` fixture should yield headers for user_id `"u1"`. The `sse_bus` fixture should yield a fresh `SSEBus()`.)

- [ ] **Step 2: Run, verify FAIL**

```
cd apps/orchestrator && uv run pytest tests/unit/test_users_events_routes.py -v
```
Expected: FAIL.

- [ ] **Step 3: Implement**

Create `apps/orchestrator/app/routes/users_events.py`. Mirror the existing SSE handler in `routes/sync.py` (which handles `?token=<JWT>` for EventSource). Look at how it does JWT verification both via header and query string, and replicate.

```python
import asyncio
import json
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request
from sse_starlette.sse import EventSourceResponse

from app.core.deps import CurrentUser, get_sse_bus, verify_clerk_jwt_from_header_or_query

router = APIRouter(prefix="/api/v1/users", tags=["users-events"])


@router.get("/me/events")
async def user_events(
    request: Request,
    token: str | None = Query(default=None),
    sse_bus=Depends(get_sse_bus),
):
    user = await verify_clerk_jwt_from_header_or_query(request, token)
    queue = sse_bus.subscribe_user(user.id)

    async def gen():
        try:
            while not await request.is_disconnected():
                try:
                    msg = await asyncio.wait_for(queue.get(), timeout=15.0)
                    yield {"event": "message", "data": json.dumps(msg)}
                except asyncio.TimeoutError:
                    yield {"event": "keepalive", "data": ""}
        finally:
            sse_bus.unsubscribe_user(user.id, queue)

    return EventSourceResponse(gen())
```

If `verify_clerk_jwt_from_header_or_query` doesn't exist as a shared util, extract it from `routes/sync.py` into `core/security.py` first.

- [ ] **Step 4: Register**

In `apps/orchestrator/app/main.py`:

```python
from app.routes import users_events
app.include_router(users_events.router)
```

- [ ] **Step 5: Run, verify PASS**

```
cd apps/orchestrator && uv run pytest tests/unit/test_users_events_routes.py -v
```
Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add apps/orchestrator/app/routes/users_events.py apps/orchestrator/app/core/security.py apps/orchestrator/app/main.py apps/orchestrator/tests/unit/test_users_events_routes.py
git commit -m "feat(orchestrator): GET /api/v1/users/me/events user-channel SSE"
```

### Task 22: GET /api/v1/macros/remaining

**Files:**
- Create: `apps/orchestrator/app/routes/macros.py`
- Modify: `apps/orchestrator/app/main.py`
- Modify: `apps/orchestrator/app/core/deps.py`
- Test: extend `apps/orchestrator/tests/unit/test_macros_remaining.py` or new

- [ ] **Step 1: Write the failing test**

Append to `apps/orchestrator/tests/unit/test_macros_remaining.py`:

```python
def test_macros_remaining_endpoint(client, auth_headers, seeded_goals_and_intake) -> None:
    r = client.get("/api/v1/macros/remaining", headers=auth_headers)
    assert r.status_code == 200
    assert set(r.json().keys()) == {"remaining_calories", "remaining_protein_g"}
```

- [ ] **Step 2: Run, verify FAIL**

```
cd apps/orchestrator && uv run pytest tests/unit/test_macros_remaining.py -v -k endpoint
```
Expected: FAIL.

- [ ] **Step 3: Implement**

Create `apps/orchestrator/app/routes/macros.py`:

```python
from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.deps import CurrentUser, get_macros_remaining
from app.services.macros_remaining import MacrosRemaining

router = APIRouter(prefix="/api/v1/macros", tags=["macros"])


@router.get("/remaining")
async def remaining(
    user: Annotated[CurrentUser, Depends()],
    svc: MacrosRemaining = Depends(get_macros_remaining),
):
    return await svc.compute(user_id=user.id)
```

Add `get_macros_remaining` to `apps/orchestrator/app/core/deps.py`:

```python
def get_macros_remaining(
    goals=Depends(get_goals_repo), intake=Depends(get_intake_repo),
) -> MacrosRemaining:
    return MacrosRemaining(goals_repo=goals, intake_repo=intake)
```

Register in `apps/orchestrator/app/main.py`:
```python
from app.routes import macros
app.include_router(macros.router)
```

- [ ] **Step 4: Run, verify PASS**

```
cd apps/orchestrator && uv run pytest tests/unit/test_macros_remaining.py -v
```
Expected: all green.

- [ ] **Step 5: Commit**

```bash
git add apps/orchestrator/app/routes/macros.py apps/orchestrator/app/core/deps.py apps/orchestrator/app/main.py apps/orchestrator/tests/unit/test_macros_remaining.py
git commit -m "feat(orchestrator): GET /api/v1/macros/remaining endpoint"
```

---

## Phase 5 — Frontend foundation

### Task 23: Frontend API clients (carts, image-flow)

**Files:**
- Create: `apps/web/lib/api/imageFlow.ts`
- Create: `apps/web/lib/api/carts.ts`
- Modify: `apps/web/lib/schemas.ts`

- [ ] **Step 1: Add Zod schemas**

Append to `apps/web/lib/schemas.ts`:

```ts
import { z } from "zod";

export const RecipeKindSchema = z.enum([
  "15_min_hack", "classic_ghar", "dhaba_style",
  "macro_boost", "sattvik_jain", "pressure_cooker",
]);

export const RecipeIngredientSchema = z.object({
  name: z.string(),
  qty_value: z.number(),
  qty_unit: z.string(),
  in_pantry: z.boolean().default(false),
});

export const RecipeVariationSchema = z.object({
  kind: RecipeKindSchema,
  title: z.string(),
  summary: z.string(),
  time_min: z.number().int(),
  instructions: z.array(z.string()),
  ingredients: z.array(RecipeIngredientSchema),
  macros: z.object({ protein_g: z.number(), calories: z.number() }).nullable().optional(),
  notes: z.string().nullable().optional(),
});

export const RunResultsSchema = z.object({
  dish_name: z.string(),
  restaurants: z.array(z.object({
    restaurant_id: z.string(),
    restaurant_name: z.string(),
    item: z.object({
      id: z.string(), restaurant_id: z.string(), name: z.string(),
      description: z.string(), price_inr: z.number(),
    }),
    estimated_protein_g: z.number().nullable().optional(),
    estimated_calories: z.number().nullable().optional(),
  })),
  recipes: z.array(RecipeVariationSchema),
});

export const FoodCartLineSchema = z.object({
  item_id: z.string(), name: z.string(), qty: z.number().int(), price_inr: z.number(),
});

export const FoodCartSchema = z.object({
  user_id: z.string(),
  restaurant_id: z.string().nullable(),
  lines: z.array(FoodCartLineSchema),
  total_inr: z.number(),
});

export const GroceryCartLineSchema = z.object({
  sku_id: z.string(), name: z.string(), qty: z.number().int(),
  price_inr: z.number(), source_recipe_id: z.string().nullable().optional(),
});

export const GroceryCartSchema = z.object({
  user_id: z.string(),
  lines: z.array(GroceryCartLineSchema),
  total_inr: z.number(),
});

export type RecipeKind = z.infer<typeof RecipeKindSchema>;
export type RecipeVariation = z.infer<typeof RecipeVariationSchema>;
export type RunResults = z.infer<typeof RunResultsSchema>;
export type FoodCart = z.infer<typeof FoodCartSchema>;
export type GroceryCart = z.infer<typeof GroceryCartSchema>;
```

- [ ] **Step 2: Image flow client**

Create `apps/web/lib/api/imageFlow.ts`:

```ts
import { api } from "@/lib/api";
import { RunResultsSchema, type RunResults } from "@/lib/schemas";

export async function startImageFlow(image: File): Promise<{ run_id: string }> {
  const buffer = await image.arrayBuffer();
  const b64 = btoa(String.fromCharCode(...new Uint8Array(buffer)));
  return api.post("/api/v1/image-flow", { image_b64: b64, mime_type: image.type });
}

export async function fetchRunResults(runId: string): Promise<RunResults> {
  const data = await api.get(`/api/v1/sync/${runId}/results`);
  return RunResultsSchema.parse(data);
}
```

- [ ] **Step 3: Carts client**

Create `apps/web/lib/api/carts.ts`:

```ts
import { api } from "@/lib/api";
import {
  FoodCartSchema, GroceryCartSchema, type FoodCart, type GroceryCart,
} from "@/lib/schemas";

export async function getFoodCart(): Promise<FoodCart> {
  return FoodCartSchema.parse(await api.get("/api/v1/cart/food"));
}

export async function addFoodLine(input: {
  run_id?: string; restaurant_id: string; item_id: string; qty: number; force_clear?: boolean;
}): Promise<FoodCart> {
  return FoodCartSchema.parse(await api.post("/api/v1/cart/food/add", input));
}

export async function removeFoodLine(input: { item_id: string; qty?: number }): Promise<FoodCart> {
  return FoodCartSchema.parse(await api.post("/api/v1/cart/food/remove", input));
}

export async function checkoutFood(): Promise<{ proposed_order_id: string }> {
  return api.post("/api/v1/cart/food/checkout", {});
}

export async function getGroceryCart(): Promise<GroceryCart> {
  return GroceryCartSchema.parse(await api.get("/api/v1/cart/grocery"));
}

export async function addGroceryLine(input: {
  ingredient_text: string; qty_value: number; qty_unit: string; source_recipe_id?: string;
}): Promise<GroceryCart> {
  return GroceryCartSchema.parse(await api.post("/api/v1/cart/grocery/add", input));
}

export async function removeGroceryLine(input: { sku_id: string; qty?: number }): Promise<GroceryCart> {
  return GroceryCartSchema.parse(await api.post("/api/v1/cart/grocery/remove", input));
}

export async function addAllMissing(input: { run_id: string; recipe_kind: string }): Promise<GroceryCart> {
  return GroceryCartSchema.parse(await api.post("/api/v1/cart/grocery/add-all-missing", input));
}

export async function checkoutGrocery(): Promise<{ proposed_order_id: string }> {
  return api.post("/api/v1/cart/grocery/checkout", {});
}
```

- [ ] **Step 4: Type-check**

```
cd apps/web && pnpm exec tsc --noEmit
```
Expected: 0 errors.

- [ ] **Step 5: Commit**

```bash
git add apps/web/lib/schemas.ts apps/web/lib/api/
git commit -m "feat(web): API clients for image-flow + carts (Zod-validated)"
```

### Task 24: useUserSSE hook

**Files:**
- Create: `apps/web/lib/useUserSSE.ts`
- Read: `apps/web/lib/sse.ts` (existing per-run hook for reference)

- [ ] **Step 1: Read existing per-run SSE hook**

```
cat apps/web/lib/sse.ts
```

- [ ] **Step 2: Implement user-channel hook**

Create `apps/web/lib/useUserSSE.ts`:

```ts
"use client";
import { useAuth } from "@clerk/nextjs";
import { useEffect, useRef } from "react";

export type UserSSEEvent =
  | { type: "cart_updated"; cart_kind: "food" | "grocery"; count: number; total_inr: number }
  | { type: "awaiting_hitl"; proposed_order_id: string; kind: "food" | "grocery" }
  | { type: "order_placed"; order_id: string; kind: "food" | "grocery" };

export function useUserSSE(onEvent: (e: UserSSEEvent) => void): void {
  const { getToken } = useAuth();
  const handlerRef = useRef(onEvent);
  handlerRef.current = onEvent;

  useEffect(() => {
    let es: EventSource | null = null;
    let cancelled = false;
    (async () => {
      const token = await getToken();
      if (cancelled || !token) return;
      const base = process.env.NEXT_PUBLIC_ORCHESTRATOR_URL ?? "";
      es = new EventSource(`${base}/api/v1/users/me/events?token=${token}`);
      es.addEventListener("message", (ev) => {
        try {
          const data = JSON.parse(ev.data);
          if (data?.type) handlerRef.current(data as UserSSEEvent);
        } catch { /* keepalive or non-JSON; ignore */ }
      });
    })();
    return () => {
      cancelled = true;
      es?.close();
    };
  }, [getToken]);
}
```

- [ ] **Step 3: Type-check**

```
cd apps/web && pnpm exec tsc --noEmit
```
Expected: 0 errors.

- [ ] **Step 4: Commit**

```bash
git add apps/web/lib/useUserSSE.ts
git commit -m "feat(web): useUserSSE hook for cross-run user-channel events"
```

---

## Phase 6 — Frontend run page (cooking pill + choice screen)

### Task 25: CookingPill component

**Files:**
- Create: `apps/web/components/CookingPill.tsx`

- [ ] **Step 1: Implement**

Create `apps/web/components/CookingPill.tsx`:

```tsx
"use client";
import { Loader2 } from "lucide-react";

interface Props {
  label: string;
  step: number;
  of: number;
}

export function CookingPill({ label, step, of }: Props) {
  return (
    <div className="flex flex-col items-center gap-3 py-12">
      <div className="flex items-center gap-3 rounded-full bg-orange-50 px-6 py-3 text-orange-900 shadow-sm">
        <Loader2 className="h-5 w-5 animate-spin" />
        <span className="font-medium">{label}</span>
      </div>
      <div className="flex gap-1">
        {Array.from({ length: of }, (_, i) => (
          <div
            key={i}
            className={`h-1.5 w-10 rounded-full transition-colors ${
              i < step ? "bg-orange-500" : "bg-orange-100"
            }`}
          />
        ))}
      </div>
    </div>
  );
}
```

- [ ] **Step 2: Type-check**

```
cd apps/web && pnpm exec tsc --noEmit
```
Expected: 0 errors.

- [ ] **Step 3: Commit**

```bash
git add apps/web/components/CookingPill.tsx
git commit -m "feat(web): CookingPill component (animated state pill with progress dots)"
```

### Task 26: ChoiceScreen component

**Files:**
- Create: `apps/web/components/ChoiceScreen.tsx`

- [ ] **Step 1: Implement**

Create `apps/web/components/ChoiceScreen.tsx`:

```tsx
"use client";
import { ChefHat, Utensils } from "lucide-react";
import Link from "next/link";

interface Props {
  runId: string;
  dishName: string;
}

export function ChoiceScreen({ runId, dishName }: Props) {
  return (
    <div className="flex flex-col items-center gap-6 py-12">
      <h2 className="text-2xl font-semibold">Ready! Found options for <span className="text-orange-600">{dishName}</span></h2>
      <div className="grid gap-4 sm:grid-cols-2">
        <Link
          href={`/sync/${runId}/order`}
          className="group flex flex-col items-center gap-3 rounded-2xl border-2 border-orange-200 bg-orange-50 p-8 transition-colors hover:bg-orange-100 sm:w-72"
        >
          <Utensils className="h-12 w-12 text-orange-500" />
          <span className="text-xl font-semibold">Let's Order</span>
          <span className="text-sm text-orange-700">Restaurants serving this dish</span>
        </Link>
        <Link
          href={`/sync/${runId}/cook`}
          className="group flex flex-col items-center gap-3 rounded-2xl border-2 border-emerald-200 bg-emerald-50 p-8 transition-colors hover:bg-emerald-100 sm:w-72"
        >
          <ChefHat className="h-12 w-12 text-emerald-500" />
          <span className="text-xl font-semibold">Let's Cook</span>
          <span className="text-sm text-emerald-700">Recipes to make it at home</span>
        </Link>
      </div>
    </div>
  );
}
```

- [ ] **Step 2: Type-check**

```
cd apps/web && pnpm exec tsc --noEmit
```
Expected: 0 errors.

- [ ] **Step 3: Commit**

```bash
git add apps/web/components/ChoiceScreen.tsx
git commit -m "feat(web): ChoiceScreen component (Let's Order / Let's Cook buttons)"
```

### Task 27: Replace /sync/[runId]/page.tsx body

**Files:**
- Modify: `apps/web/app/sync/[runId]/page.tsx`
- Read: existing page for reference

- [ ] **Step 1: Read existing page**

```
cat apps/web/app/sync/[runId]/page.tsx
```

- [ ] **Step 2: Rewrite**

Replace `apps/web/app/sync/[runId]/page.tsx` with:

```tsx
"use client";
import { use, useEffect, useState } from "react";

import { ChoiceScreen } from "@/components/ChoiceScreen";
import { CookingPill } from "@/components/CookingPill";
import { HITLApprovalCard } from "@/components/HITLApprovalCard";
import { useSyncEvents, type SyncEvent } from "@/lib/sse";
import { fetchRunResults } from "@/lib/api/imageFlow";
import type { RunResults } from "@/lib/schemas";

interface Props {
  params: Promise<{ runId: string }>;
}

export default function SyncRunPage({ params }: Props) {
  const { runId } = use(params);
  const [pill, setPill] = useState<{ label: string; step: number; of: number }>({
    label: "Tasting the picture", step: 1, of: 3,
  });
  const [phase, setPhase] = useState<"cooking" | "ready" | "hitl" | "error">("cooking");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [proposedOrderId, setProposedOrderId] = useState<string | null>(null);
  const [results, setResults] = useState<RunResults | null>(null);

  useSyncEvents(runId, (event: SyncEvent) => {
    if (event.type === "cooking_state") {
      setPill({ label: event.label, step: event.step, of: event.of });
    } else if (event.type === "ready") {
      setPhase("ready");
    } else if (event.type === "awaiting_hitl") {
      setProposedOrderId(event.proposed_order_id);
      setPhase("hitl");
    } else if (event.type === "error") {
      setErrorMsg(event.message);
      setPhase("error");
    }
  });

  useEffect(() => {
    if (phase !== "ready") return;
    fetchRunResults(runId).then(setResults).catch(() => setErrorMsg("Failed to load results"));
  }, [phase, runId]);

  if (phase === "error") {
    return (
      <div className="mx-auto max-w-2xl py-16 text-center">
        <p className="text-red-600">{errorMsg ?? "Something went wrong."}</p>
      </div>
    );
  }
  if (phase === "hitl" && proposedOrderId) {
    return <HITLApprovalCard proposedOrderId={proposedOrderId} />;
  }
  if (phase === "ready" && results) {
    return <ChoiceScreen runId={runId} dishName={results.dish_name} />;
  }
  return <CookingPill label={pill.label} step={pill.step} of={pill.of} />;
}
```

- [ ] **Step 3: Update useSyncEvents type signature**

If `apps/web/lib/sse.ts` doesn't yet emit `cooking_state` and `ready` types, extend the `SyncEvent` discriminated union:

```ts
export type SyncEvent =
  | { type: "cooking_state"; label: string; step: number; of: number }
  | { type: "ready" }
  | { type: "awaiting_hitl"; proposed_order_id: string }
  | { type: "node"; node: string; status: "done" }   // legacy, kept for transition
  | { type: "error"; message: string }
  | { type: "done" };
```

- [ ] **Step 4: Type-check**

```
cd apps/web && pnpm exec tsc --noEmit
```
Expected: 0 errors.

- [ ] **Step 5: Commit**

```bash
git add apps/web/app/sync/[runId]/page.tsx apps/web/lib/sse.ts
git commit -m "feat(web): replace SyncEventStream with CookingPill + ChoiceScreen on /sync/[runId]"
```

---

## Phase 7 — Frontend dashboard simplification

### Task 28: Cook-or-Order entry on dashboard

**Files:**
- Modify: `apps/web/app/dashboard/page.tsx`
- Read: existing dashboard

- [ ] **Step 1: Read existing dashboard**

```
cat apps/web/app/dashboard/page.tsx
```

- [ ] **Step 2: Add inline image-flow card**

Find the Image-to-Cart entry section and replace it with a "Cook or Order" card whose action is the inline upload + submit, calling `startImageFlow` and pushing to `/sync/{run_id}`:

```tsx
import { useRouter } from "next/navigation";
import { useState } from "react";
import { startImageFlow } from "@/lib/api/imageFlow";
import { ImageDropzone } from "@/components/ImageDropzone";

function CookOrOrderCard() {
  const router = useRouter();
  const [file, setFile] = useState<File | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const onSubmit = async () => {
    if (!file) return;
    setSubmitting(true);
    try {
      const { run_id } = await startImageFlow(file);
      router.push(`/sync/${run_id}`);
    } finally {
      setSubmitting(false);
    }
  };
  return (
    <div className="rounded-xl border p-6">
      <h3 className="text-lg font-semibold">Cook or Order</h3>
      <p className="mt-1 text-sm text-muted-foreground">
        Upload a food photo. We'll find restaurants serving it and show recipes to make it at home.
      </p>
      <div className="mt-4">
        <ImageDropzone onFile={setFile} />
      </div>
      <button
        onClick={onSubmit}
        disabled={!file || submitting}
        className="mt-4 rounded-md bg-orange-500 px-4 py-2 font-medium text-white disabled:opacity-50"
      >
        {submitting ? "Starting..." : "Submit"}
      </button>
    </div>
  );
}
```

Render `<CookOrOrderCard />` in place of the prior image-to-cart entry. Keep the "Get Tonight's Recommendation" card unchanged.

- [ ] **Step 3: Type-check + manual verify**

```
cd apps/web && pnpm exec tsc --noEmit
pnpm --filter web dev
# Visit /dashboard, confirm card renders and submit button works
```

- [ ] **Step 4: Commit**

```bash
git add apps/web/app/dashboard/page.tsx
git commit -m "feat(web): inline Cook-or-Order entry card on dashboard"
```

---

## Phase 8 — Frontend Order page

### Task 29: RestaurantCard component

**Files:**
- Create: `apps/web/components/RestaurantCard.tsx`

- [ ] **Step 1: Implement**

Create `apps/web/components/RestaurantCard.tsx`:

```tsx
"use client";
import { useState } from "react";

import { addFoodLine } from "@/lib/api/carts";
import type { RunResults } from "@/lib/schemas";

type Restaurant = RunResults["restaurants"][number];

interface Props {
  restaurant: Restaurant;
  runId: string;
  estimatedMacros?: { protein_g: number; calories: number };
  onAdded?: () => void;
}

export function RestaurantCard({ restaurant, runId, estimatedMacros, onAdded }: Props) {
  const [adding, setAdding] = useState(false);
  const [conflict, setConflict] = useState<{ current_restaurant_id: string } | null>(null);

  const add = async (force_clear = false) => {
    setAdding(true);
    try {
      await addFoodLine({
        run_id: runId,
        restaurant_id: restaurant.restaurant_id,
        item_id: restaurant.item.id,
        qty: 1,
        force_clear,
      });
      setConflict(null);
      onAdded?.();
    } catch (err: any) {
      const detail = err?.response?.detail;
      if (detail?.code === "different_restaurant") {
        setConflict(detail);
      } else {
        // other errors bubble through to a toast in higher-level handler
        throw err;
      }
    } finally {
      setAdding(false);
    }
  };

  return (
    <div className="flex flex-col gap-3 rounded-xl border p-4">
      <div>
        <h3 className="font-semibold">{restaurant.restaurant_name}</h3>
        <p className="text-sm text-muted-foreground">{restaurant.item.name}</p>
      </div>
      {estimatedMacros && (
        <div className="flex gap-2 text-xs">
          <span className="rounded-full bg-emerald-50 px-2 py-1 text-emerald-700">
            {estimatedMacros.protein_g}g protein
          </span>
          <span className="rounded-full bg-orange-50 px-2 py-1 text-orange-700">
            {estimatedMacros.calories} kcal
          </span>
        </div>
      )}
      <div className="flex items-center justify-between">
        <span className="font-medium">₹{restaurant.item.price_inr}</span>
        <button
          onClick={() => add(false)}
          disabled={adding}
          className="rounded-md bg-orange-500 px-3 py-1.5 text-sm font-medium text-white disabled:opacity-50"
        >
          {adding ? "Adding..." : "Add to cart"}
        </button>
      </div>
      {conflict && (
        <div className="rounded-md bg-amber-50 p-2 text-xs text-amber-900">
          Your cart has items from another restaurant.{" "}
          <button onClick={() => add(true)} className="font-medium underline">
            Clear cart and add this
          </button>
        </div>
      )}
    </div>
  );
}
```

- [ ] **Step 2: Type-check**

```
cd apps/web && pnpm exec tsc --noEmit
```
Expected: 0 errors.

- [ ] **Step 3: Commit**

```bash
git add apps/web/components/RestaurantCard.tsx
git commit -m "feat(web): RestaurantCard component with conflict surface"
```

### Task 30: /sync/[runId]/order/page.tsx with goal-friendly toggle

**Files:**
- Create: `apps/web/app/sync/[runId]/order/page.tsx`

- [ ] **Step 1: Implement**

Create `apps/web/app/sync/[runId]/order/page.tsx`:

```tsx
"use client";
import { use, useEffect, useMemo, useState } from "react";

import { RestaurantCard } from "@/components/RestaurantCard";
import { fetchRunResults } from "@/lib/api/imageFlow";
import { api } from "@/lib/api";
import type { RunResults } from "@/lib/schemas";

interface Props { params: Promise<{ runId: string }> }

interface Remaining { remaining_calories: number; remaining_protein_g: number }

export default function OrderPage({ params }: Props) {
  const { runId } = use(params);
  const [results, setResults] = useState<RunResults | null>(null);
  const [remaining, setRemaining] = useState<Remaining | null>(null);
  const [goalFriendly, setGoalFriendly] = useState(true);

  useEffect(() => {
    fetchRunResults(runId).then(setResults);
    api.get<Remaining>("/api/v1/macros/remaining").then(setRemaining);
  }, [runId]);

  // Sort: when ON, ascending |estimated_calories - remaining_calories|, over-budget last.
  // The Assembler pre-fills `restaurants[].estimated_calories` via NutritionEstimator.
  const sorted = useMemo(() => {
    if (!results) return [];
    if (!goalFriendly || !remaining) return results.restaurants;
    const target = remaining.remaining_calories;
    return [...results.restaurants].sort((a, b) => {
      const ac = (a as any).estimated_calories ?? Number.POSITIVE_INFINITY;
      const bc = (b as any).estimated_calories ?? Number.POSITIVE_INFINITY;
      const aOver = ac > target ? 1 : 0;
      const bOver = bc > target ? 1 : 0;
      if (aOver !== bOver) return aOver - bOver;
      return Math.abs(ac - target) - Math.abs(bc - target);
    });
  }, [results, remaining, goalFriendly]);

  if (!results) return <div className="py-12 text-center">Loading...</div>;

  return (
    <div className="mx-auto max-w-5xl px-4 py-8">
      <div className="mb-6 flex items-center justify-between">
        <h1 className="text-2xl font-semibold">
          Restaurants for <span className="text-orange-600">{results.dish_name}</span>
        </h1>
        {remaining && (
          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={goalFriendly}
              onChange={(e) => setGoalFriendly(e.target.checked)}
            />
            Goal-friendly
          </label>
        )}
      </div>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {sorted.map((r) => (
          <RestaurantCard
            key={r.item.id}
            restaurant={r}
            runId={runId}
            estimatedMacros={
              r.estimated_protein_g != null && r.estimated_calories != null
                ? { protein_g: r.estimated_protein_g, calories: r.estimated_calories }
                : undefined
            }
          />
        ))}
      </div>
    </div>
  );
}
```

Note: the macro-estimation-per-item integration uses the existing `nutrition_cache` via a per-item endpoint. If that endpoint doesn't exist, the card just doesn't show the macro badge (it's optional). A follow-up task can wire it up; spec §7.6 calls this out as reusing existing nutrition estimator.

- [ ] **Step 2: Type-check**

```
cd apps/web && pnpm exec tsc --noEmit
```
Expected: 0 errors.

- [ ] **Step 3: Commit**

```bash
git add apps/web/app/sync/[runId]/order/page.tsx
git commit -m "feat(web): /sync/[runId]/order page with goal-friendly toggle"
```

---

## Phase 9 — Frontend Cook page

### Task 31: RecipeCard + IngredientsCard + IngredientRow

**Files:**
- Create: `apps/web/components/RecipeCard.tsx`
- Create: `apps/web/components/IngredientsCard.tsx`
- Create: `apps/web/components/IngredientRow.tsx`

- [ ] **Step 1: IngredientRow**

Create `apps/web/components/IngredientRow.tsx`:

```tsx
"use client";
import { Check, Minus, Plus } from "lucide-react";
import { useState } from "react";

import { addGroceryLine, removeGroceryLine } from "@/lib/api/carts";
import type { RecipeVariation } from "@/lib/schemas";

type Ingredient = RecipeVariation["ingredients"][number];

interface Props {
  ingredient: Ingredient;
  recipeId: string;
}

export function IngredientRow({ ingredient, recipeId }: Props) {
  const [count, setCount] = useState(0);
  const [busy, setBusy] = useState(false);
  const [skuId, setSkuId] = useState<string | null>(null);

  if (ingredient.in_pantry) {
    return (
      <div className="flex items-center justify-between gap-3 py-2">
        <div className="flex-1">
          <span className="text-sm">{ingredient.name}</span>
          <span className="ml-2 text-xs text-muted-foreground">
            {ingredient.qty_value} {ingredient.qty_unit}
          </span>
        </div>
        <span className="flex items-center gap-1 rounded-full bg-emerald-50 px-2 py-1 text-xs text-emerald-700">
          <Check className="h-3 w-3" /> in pantry
        </span>
      </div>
    );
  }

  const inc = async () => {
    setBusy(true);
    try {
      const cart = await addGroceryLine({
        ingredient_text: ingredient.name,
        qty_value: ingredient.qty_value,
        qty_unit: ingredient.qty_unit,
        source_recipe_id: recipeId,
      });
      // Find the line that matches the most recently added ingredient name
      const line = cart.lines.find((l) => l.name.toLowerCase().includes(ingredient.name.toLowerCase()));
      if (line) {
        setSkuId(line.sku_id);
        setCount(line.qty);
      }
    } finally {
      setBusy(false);
    }
  };

  const dec = async () => {
    if (!skuId || count === 0) return;
    setBusy(true);
    try {
      await removeGroceryLine({ sku_id: skuId, qty: 1 });
      setCount((c) => Math.max(0, c - 1));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="flex items-center justify-between gap-3 py-2">
      <div className="flex-1">
        <span className="text-sm">{ingredient.name}</span>
        <span className="ml-2 text-xs text-muted-foreground">
          {ingredient.qty_value} {ingredient.qty_unit}
        </span>
      </div>
      <div className="flex items-center gap-1">
        <button
          onClick={dec}
          disabled={busy || count === 0}
          className="rounded-md border p-1 disabled:opacity-30"
        >
          <Minus className="h-3 w-3" />
        </button>
        <span className={`min-w-[1.5rem] text-center text-sm ${count > 0 ? "font-semibold text-emerald-600" : ""}`}>
          {count}
        </span>
        <button
          onClick={inc}
          disabled={busy}
          className="rounded-md border p-1 disabled:opacity-30"
        >
          <Plus className="h-3 w-3" />
        </button>
      </div>
    </div>
  );
}
```

- [ ] **Step 2: IngredientsCard**

Create `apps/web/components/IngredientsCard.tsx`:

```tsx
"use client";
import { useState } from "react";

import { IngredientRow } from "@/components/IngredientRow";
import { addAllMissing } from "@/lib/api/carts";
import type { RecipeVariation } from "@/lib/schemas";

interface Props {
  recipe: RecipeVariation;
  recipeId: string;
  runId: string;
}

export function IngredientsCard({ recipe, recipeId, runId }: Props) {
  const [adding, setAdding] = useState(false);
  const onAddAll = async () => {
    setAdding(true);
    try {
      await addAllMissing({ run_id: runId, recipe_kind: recipe.kind });
    } finally {
      setAdding(false);
    }
  };

  const missing = recipe.ingredients.filter((i) => !i.in_pantry);

  return (
    <div className="flex h-full flex-col rounded-xl border bg-white p-4">
      <div className="flex items-center justify-between border-b pb-3">
        <h4 className="font-semibold">Ingredients</h4>
        <button
          onClick={onAddAll}
          disabled={adding || missing.length === 0}
          className="rounded-md bg-emerald-500 px-3 py-1 text-xs font-medium text-white disabled:opacity-50"
        >
          {adding ? "Adding..." : `Add all ${missing.length} missing`}
        </button>
      </div>
      <div className="overflow-y-auto pt-2">
        {recipe.ingredients.map((ing, i) => (
          <IngredientRow key={`${ing.name}-${i}`} ingredient={ing} recipeId={recipeId} />
        ))}
      </div>
    </div>
  );
}
```

- [ ] **Step 3: RecipeCard**

Create `apps/web/components/RecipeCard.tsx`:

```tsx
"use client";
import { ChevronDown, ChevronRight, Clock } from "lucide-react";
import { useState } from "react";

import { IngredientsCard } from "@/components/IngredientsCard";
import type { RecipeVariation } from "@/lib/schemas";

interface Props {
  recipe: RecipeVariation;
  runId: string;
}

const KIND_ACCENT: Record<RecipeVariation["kind"], string> = {
  "15_min_hack": "bg-yellow-50 text-yellow-900",
  "classic_ghar": "bg-orange-50 text-orange-900",
  "dhaba_style": "bg-red-50 text-red-900",
  "macro_boost": "bg-emerald-50 text-emerald-900",
  "sattvik_jain": "bg-purple-50 text-purple-900",
  "pressure_cooker": "bg-blue-50 text-blue-900",
};

export function RecipeCard({ recipe, runId }: Props) {
  const [expanded, setExpanded] = useState(false);
  const recipeId = `${runId}::${recipe.kind}`;

  return (
    <div className="grid gap-4 md:grid-cols-[3fr_2fr]">
      <div className="rounded-xl border bg-white p-4">
        <button
          onClick={() => setExpanded((e) => !e)}
          className="flex w-full items-start gap-2 text-left"
        >
          {expanded ? <ChevronDown className="mt-1 h-4 w-4" /> : <ChevronRight className="mt-1 h-4 w-4" />}
          <div className="flex-1">
            <div className="flex items-center gap-2">
              <h3 className="font-semibold">{recipe.title}</h3>
              <span className={`rounded-full px-2 py-0.5 text-xs ${KIND_ACCENT[recipe.kind]}`}>
                {recipe.kind.replace(/_/g, " ")}
              </span>
              <span className="ml-auto flex items-center gap-1 text-xs text-muted-foreground">
                <Clock className="h-3 w-3" /> {recipe.time_min} min
              </span>
            </div>
            <p className="mt-2 text-sm text-muted-foreground">{recipe.summary}</p>
            {recipe.macros && (
              <div className="mt-2 flex gap-2 text-xs">
                <span className="rounded-full bg-emerald-50 px-2 py-0.5 text-emerald-700">
                  {recipe.macros.protein_g}g protein
                </span>
                <span className="rounded-full bg-orange-50 px-2 py-0.5 text-orange-700">
                  {recipe.macros.calories} kcal
                </span>
              </div>
            )}
          </div>
        </button>
        {expanded && (
          <ol className="mt-4 list-decimal space-y-2 pl-6 text-sm">
            {recipe.instructions.map((step, i) => <li key={i}>{step}</li>)}
          </ol>
        )}
      </div>
      <IngredientsCard recipe={recipe} recipeId={recipeId} runId={runId} />
    </div>
  );
}
```

- [ ] **Step 4: Type-check**

```
cd apps/web && pnpm exec tsc --noEmit
```
Expected: 0 errors.

- [ ] **Step 5: Commit**

```bash
git add apps/web/components/RecipeCard.tsx apps/web/components/IngredientsCard.tsx apps/web/components/IngredientRow.tsx
git commit -m "feat(web): RecipeCard + IngredientsCard + IngredientRow with +/- → grocery cart"
```

### Task 32: /sync/[runId]/cook/page.tsx

**Files:**
- Create: `apps/web/app/sync/[runId]/cook/page.tsx`

- [ ] **Step 1: Implement**

Create `apps/web/app/sync/[runId]/cook/page.tsx`:

```tsx
"use client";
import { use, useEffect, useState } from "react";

import { RecipeCard } from "@/components/RecipeCard";
import { fetchRunResults } from "@/lib/api/imageFlow";
import type { RunResults } from "@/lib/schemas";

interface Props { params: Promise<{ runId: string }> }

export default function CookPage({ params }: Props) {
  const { runId } = use(params);
  const [results, setResults] = useState<RunResults | null>(null);

  useEffect(() => {
    fetchRunResults(runId).then(setResults);
  }, [runId]);

  if (!results) return <div className="py-12 text-center">Loading...</div>;

  return (
    <div className="mx-auto max-w-6xl px-4 py-8">
      <h1 className="mb-6 text-2xl font-semibold">
        Cook <span className="text-emerald-600">{results.dish_name}</span> at home
        <span className="ml-2 text-base font-normal text-muted-foreground">
          ({results.recipes.length} variation{results.recipes.length === 1 ? "" : "s"})
        </span>
      </h1>
      <div className="space-y-6">
        {results.recipes.map((r) => (
          <RecipeCard key={r.kind} recipe={r} runId={runId} />
        ))}
      </div>
    </div>
  );
}
```

- [ ] **Step 2: Type-check + manual smoke test**

```
cd apps/web && pnpm exec tsc --noEmit
pnpm --filter web dev
# Upload an image, click submit, wait for "Ready", click Let's Cook,
# verify recipe cards expand and +/- adds to cart (badge updates after T35).
```

- [ ] **Step 3: Commit**

```bash
git add apps/web/app/sync/[runId]/cook/page.tsx
git commit -m "feat(web): /sync/[runId]/cook page with recipe + ingredients pairs"
```

---

## Phase 10 — Frontend dual cart in navbar

### Task 33: NavCart + CartDrawer components

**Files:**
- Create: `apps/web/components/NavCart.tsx`
- Create: `apps/web/components/CartDrawer.tsx`

- [ ] **Step 1: CartDrawer**

Create `apps/web/components/CartDrawer.tsx`:

```tsx
"use client";
import { X } from "lucide-react";
import { useEffect, useState } from "react";

import {
  checkoutFood, checkoutGrocery,
  getFoodCart, getGroceryCart,
  removeFoodLine, removeGroceryLine,
} from "@/lib/api/carts";
import type { FoodCart, GroceryCart } from "@/lib/schemas";

type CartKind = "food" | "grocery";

interface Props {
  kind: CartKind;
  open: boolean;
  onClose: () => void;
}

export function CartDrawer({ kind, open, onClose }: Props) {
  const [cart, setCart] = useState<FoodCart | GroceryCart | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!open) return;
    (async () => {
      setCart(await (kind === "food" ? getFoodCart() : getGroceryCart()));
    })();
  }, [open, kind]);

  if (!open) return null;

  const isFood = kind === "food";
  const food = isFood ? (cart as FoodCart | null) : null;
  const grocery = !isFood ? (cart as GroceryCart | null) : null;

  const onCheckout = async () => {
    setBusy(true);
    try {
      if (isFood) await checkoutFood(); else await checkoutGrocery();
      onClose();
    } finally {
      setBusy(false);
    }
  };

  const removeLine = async (lineKey: string) => {
    if (isFood) {
      const updated = await removeFoodLine({ item_id: lineKey });
      setCart(updated);
    } else {
      const updated = await removeGroceryLine({ sku_id: lineKey });
      setCart(updated);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex">
      <div className="flex-1 bg-black/40" onClick={onClose} />
      <div className="flex w-96 flex-col bg-white shadow-2xl">
        <div className="flex items-center justify-between border-b p-4">
          <h2 className="text-lg font-semibold">
            {isFood ? "Food Cart" : "Grocery Cart"}
          </h2>
          <button onClick={onClose}><X className="h-5 w-5" /></button>
        </div>
        {isFood && food?.restaurant_id && (
          <div className="border-b bg-amber-50 px-4 py-2 text-xs text-amber-900">
            All items must be from the same restaurant.
          </div>
        )}
        <div className="flex-1 overflow-y-auto p-4">
          {!cart ? (
            <p className="text-sm text-muted-foreground">Loading...</p>
          ) : cart.lines.length === 0 ? (
            <p className="text-sm text-muted-foreground">Your cart is empty.</p>
          ) : (
            <div className="space-y-3">
              {cart.lines.map((l, i) => {
                const key = "item_id" in l ? l.item_id : l.sku_id;
                return (
                  <div key={`${key}-${i}`} className="flex items-center justify-between gap-2 rounded-md border p-2">
                    <div className="flex-1">
                      <p className="text-sm font-medium">{l.name}</p>
                      <p className="text-xs text-muted-foreground">qty {l.qty} · ₹{l.price_inr * l.qty}</p>
                    </div>
                    <button onClick={() => removeLine(key)} className="text-xs text-red-600 hover:underline">
                      Remove
                    </button>
                  </div>
                );
              })}
            </div>
          )}
        </div>
        {cart && cart.lines.length > 0 && (
          <div className="border-t p-4">
            <div className="mb-2 flex justify-between font-medium">
              <span>Total</span><span>₹{cart.total_inr}</span>
            </div>
            <button
              onClick={onCheckout}
              disabled={busy}
              className="w-full rounded-md bg-orange-500 py-2 font-medium text-white disabled:opacity-50"
            >
              {busy ? "Submitting..." : "Checkout"}
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
```

- [ ] **Step 2: NavCart**

Create `apps/web/components/NavCart.tsx`:

```tsx
"use client";
import { ShoppingBag, Utensils } from "lucide-react";
import { useEffect, useState } from "react";

import { CartDrawer } from "@/components/CartDrawer";
import { getFoodCart, getGroceryCart } from "@/lib/api/carts";
import { useUserSSE } from "@/lib/useUserSSE";

type CartKind = "food" | "grocery";

interface Props { kind: CartKind }

export function NavCart({ kind }: Props) {
  const [count, setCount] = useState(0);
  const [open, setOpen] = useState(false);

  useEffect(() => {
    (async () => {
      const cart = await (kind === "food" ? getFoodCart() : getGroceryCart());
      setCount(cart.lines.reduce((s, l) => s + l.qty, 0));
    })();
  }, [kind]);

  useUserSSE((event) => {
    if (event.type === "cart_updated" && event.cart_kind === kind) {
      setCount(event.count);
    } else if (event.type === "order_placed" && event.kind === kind) {
      setCount(0);
    }
  });

  const Icon = kind === "food" ? Utensils : ShoppingBag;
  return (
    <>
      <button onClick={() => setOpen(true)} className="relative p-2">
        <Icon className="h-5 w-5" />
        {count > 0 && (
          <span className="absolute -right-1 -top-1 flex h-4 w-4 items-center justify-center rounded-full bg-red-500 text-[10px] font-medium text-white">
            {count}
          </span>
        )}
      </button>
      <CartDrawer kind={kind} open={open} onClose={() => setOpen(false)} />
    </>
  );
}
```

- [ ] **Step 3: Type-check**

```
cd apps/web && pnpm exec tsc --noEmit
```
Expected: 0 errors.

- [ ] **Step 4: Commit**

```bash
git add apps/web/components/NavCart.tsx apps/web/components/CartDrawer.tsx
git commit -m "feat(web): NavCart icon + CartDrawer with live count via useUserSSE"
```

### Task 34: Wire NavCart into layout

**Files:**
- Modify: `apps/web/app/layout.tsx` (or whichever file owns the navbar)

- [ ] **Step 1: Locate the navbar**

```
grep -l "Dashboard" apps/web/app/layout.tsx apps/web/components/ 2>/dev/null
```

- [ ] **Step 2: Add the dual cart**

In the authenticated section of the navbar (under `<SignedIn>`):

```tsx
import { NavCart } from "@/components/NavCart";
// ...
<SignedIn>
  {/* existing nav links */}
  <div className="flex items-center gap-2">
    <NavCart kind="food" />
    <NavCart kind="grocery" />
  </div>
  <UserButton />
</SignedIn>
```

- [ ] **Step 3: Type-check + manual verify**

```
cd apps/web && pnpm exec tsc --noEmit
pnpm --filter web dev
# Visit /dashboard, confirm two cart icons in navbar.
# Add a grocery item from /sync/[runId]/cook and verify the badge updates without refresh.
```

- [ ] **Step 4: Commit**

```bash
git add apps/web/app/layout.tsx
git commit -m "feat(web): mount dual NavCart (food + grocery) in navbar"
```

---

## Phase 11 — HITLApprovalCard extension for cart checkouts

### Task 35: HITLApprovalCard listens to user-channel SSE

**Files:**
- Modify: `apps/web/components/HITLApprovalCard.tsx`

- [ ] **Step 1: Read existing component**

```
cat apps/web/components/HITLApprovalCard.tsx
```

- [ ] **Step 2: Generalize approval source**

The component currently mounts on `/sync/[runId]` and fetches the proposed-order payload by ID. We extend it so a global toaster-style instance also lives in the navbar zone, listening to user-channel `awaiting_hitl` events:

Create `apps/web/components/HITLToaster.tsx`:

```tsx
"use client";
import { useState } from "react";

import { HITLApprovalCard } from "@/components/HITLApprovalCard";
import { useUserSSE } from "@/lib/useUserSSE";

export function HITLToaster() {
  const [pending, setPending] = useState<{ id: string; kind: "food" | "grocery" } | null>(null);

  useUserSSE((event) => {
    if (event.type === "awaiting_hitl") {
      setPending({ id: event.proposed_order_id, kind: event.kind });
    } else if (event.type === "order_placed") {
      setPending(null);
    }
  });

  if (!pending) return null;
  return (
    <div className="fixed bottom-4 right-4 z-40 max-w-md">
      <HITLApprovalCard proposedOrderId={pending.id} kind={pending.kind} onDone={() => setPending(null)} />
    </div>
  );
}
```

Modify `HITLApprovalCard.tsx` to accept an optional `kind` and `onDone` callback. When approving, on success it calls `onDone?.()`.

- [ ] **Step 3: Mount HITLToaster in layout**

In `apps/web/app/layout.tsx`, inside `<SignedIn>` (before closing `</body>`):

```tsx
import { HITLToaster } from "@/components/HITLToaster";
// ...
<SignedIn>
  {/* navbar etc. */}
  <HITLToaster />
</SignedIn>
{children}
```

- [ ] **Step 4: Type-check + manual verify**

```
cd apps/web && pnpm exec tsc --noEmit
pnpm --filter web dev
# Add an item, click checkout in cart drawer, confirm HITL toast appears with Approve button.
```

- [ ] **Step 5: Commit**

```bash
git add apps/web/components/HITLApprovalCard.tsx apps/web/components/HITLToaster.tsx apps/web/app/layout.tsx
git commit -m "feat(web): HITLToaster for cart checkout approvals via user-channel SSE"
```

---

## Phase 12 — End-to-end tests

### Task 36: Playwright — image upload happy path through Let's Cook

**Files:**
- Create: `apps/web/tests/e2e/cook-or-order.spec.ts`

- [ ] **Step 1: Write the test**

Create `apps/web/tests/e2e/cook-or-order.spec.ts`:

```ts
import { test, expect } from "@playwright/test";
import path from "path";

test("upload → cooking → choice → cook → +/- adds to grocery cart", async ({ page }) => {
  // Auth with the test user (existing fixture in this repo wires Clerk testing)
  await page.goto("/dashboard");
  await page.setInputFiles(
    'input[type="file"]',
    path.join(__dirname, "fixtures/butter-chicken.jpg"),
  );
  await page.getByRole("button", { name: "Submit" }).click();

  // Cooking pill cycles
  await expect(page.getByText("Tasting the picture")).toBeVisible();
  await expect(page.getByText("Cooking up options")).toBeVisible({ timeout: 15_000 });
  await expect(page.getByText("Plating up")).toBeVisible({ timeout: 15_000 });

  // Choice screen reveals
  await expect(page.getByRole("link", { name: /Let's Cook/ })).toBeVisible({ timeout: 15_000 });
  await page.getByRole("link", { name: /Let's Cook/ }).click();

  // Recipe + ingredients pair
  await expect(page.getByText(/Classic Ghar-Style|classic ghar/i)).toBeVisible();

  // Click + on first non-pantry ingredient
  const plusButton = page.locator('button[aria-label="add"]').first();
  // Fallback: first plus icon button
  await page.locator("button:has(svg.lucide-plus)").first().click();

  // Navbar grocery cart badge becomes 1
  await expect(page.locator('[aria-label="grocery cart"] .bg-red-500')).toHaveText("1");
});
```

Drop a JPEG fixture into `apps/web/tests/e2e/fixtures/butter-chicken.jpg`.

- [ ] **Step 2: Run, verify PASS**

```
cd apps/web && pnpm exec playwright test cook-or-order.spec.ts
```
Expected: 1 passed (assumes full stack is up via `make dev`).

- [ ] **Step 3: Commit**

```bash
git add apps/web/tests/e2e/cook-or-order.spec.ts apps/web/tests/e2e/fixtures/
git commit -m "test(web): e2e for upload → cooking → cook → grocery cart add"
```

### Task 37: Playwright — Let's Order checkout with HITL

**Files:**
- Modify: `apps/web/tests/e2e/cook-or-order.spec.ts` (extend) or new file

- [ ] **Step 1: Add the test**

Append to `cook-or-order.spec.ts`:

```ts
test("upload → choice → order → add → checkout → HITL approve", async ({ page }) => {
  await page.goto("/dashboard");
  await page.setInputFiles(
    'input[type="file"]',
    path.join(__dirname, "fixtures/butter-chicken.jpg"),
  );
  await page.getByRole("button", { name: "Submit" }).click();
  await page.getByRole("link", { name: /Let's Order/ }).click({ timeout: 30_000 });

  await expect(page.getByText(/Restaurants for/)).toBeVisible();
  await page.getByRole("button", { name: "Add to cart" }).first().click();

  await page.locator('button:has(svg.lucide-utensils)').click();   // food cart icon
  await page.getByRole("button", { name: "Checkout" }).click();

  // HITLToaster fires
  await expect(page.getByRole("button", { name: /Approve/ })).toBeVisible({ timeout: 5_000 });
  await page.getByRole("button", { name: /Approve/ }).click();

  // Cart badge resets
  await expect(page.locator('[aria-label="food cart"] .bg-red-500')).not.toBeVisible({ timeout: 10_000 });
});
```

- [ ] **Step 2: Run, verify PASS**

```
cd apps/web && pnpm exec playwright test cook-or-order.spec.ts
```
Expected: 2 passed.

- [ ] **Step 3: Commit**

```bash
git add apps/web/tests/e2e/cook-or-order.spec.ts
git commit -m "test(web): e2e for order → checkout → HITL approval flow"
```

---

## Phase 13 — Cleanup (delete deprecated code)

### Task 38: Delete image_to_cart graph + procurement_agent + cart_builder

**Files:**
- Delete: `apps/orchestrator/app/graphs/image_to_cart.py`
- Delete: `apps/orchestrator/app/graphs/nodes/procurement_agent.py`
- Delete: `apps/orchestrator/app/graphs/nodes/cart_builder.py`
- Delete: `apps/orchestrator/app/graphs/nodes/ingredient_extractor.py`
- Delete: `apps/orchestrator/tests/unit/test_cart_builder.py`
- Delete: `apps/orchestrator/tests/unit/test_ingredient_extractor.py`
- Modify: any places that imported them

- [ ] **Step 1: Find references**

```
cd apps/orchestrator && grep -rn "image_to_cart\|procurement_agent\|cart_builder\|ingredient_extractor" app/ tests/
```

- [ ] **Step 2: Delete files**

```
cd apps/orchestrator && rm app/graphs/image_to_cart.py app/graphs/nodes/procurement_agent.py app/graphs/nodes/cart_builder.py app/graphs/nodes/ingredient_extractor.py tests/unit/test_cart_builder.py tests/unit/test_ingredient_extractor.py
```

Remove any remaining references from `app/main.py`, `app/graphs/__init__.py`, etc.

- [ ] **Step 3: Run full backend tests, verify PASS**

```
cd apps/orchestrator && uv run pytest -v && uv run mypy app
```
Expected: green; no missing-import errors.

- [ ] **Step 4: Commit**

```bash
git add -u apps/orchestrator/
git commit -m "chore(orchestrator): remove image_to_cart graph + obsolete nodes/tests"
```

### Task 39: Delete SyncEventStream

**Files:**
- Delete: `apps/web/components/SyncEventStream.tsx`

- [ ] **Step 1: Find references**

```
cd apps/web && grep -rn "SyncEventStream" app/ components/
```

- [ ] **Step 2: Delete**

```
cd apps/web && rm components/SyncEventStream.tsx
```

Remove imports from any pages still referencing it.

- [ ] **Step 3: Type-check + lint**

```
cd apps/web && pnpm exec tsc --noEmit && pnpm lint
```
Expected: green.

- [ ] **Step 4: Commit**

```bash
git add -u apps/web/
git commit -m "chore(web): remove deprecated SyncEventStream"
```

---

## Self-Review Checklist (run at end)

Before declaring the plan implemented:

- [ ] Spec §13 acceptance criteria all check.
- [ ] `cd apps/orchestrator && uv run pytest -v && uv run mypy app && uv run ruff check .` — all green.
- [ ] `cd apps/web && pnpm exec tsc --noEmit && pnpm lint` — all green.
- [ ] `cd apps/web && pnpm exec playwright test` — both new specs green.
- [ ] `make dev` brings the full stack up locally; manual smoke through both flows.
- [ ] Daily Sync regression: a fresh Daily Sync run still produces an HITL approval card on `/sync/[runId]` (verifies §3.2 untouched).
