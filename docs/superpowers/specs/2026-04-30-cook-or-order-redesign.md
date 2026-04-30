# Cook-or-Order Redesign — Design Spec

**Date:** 2026-04-30
**Author:** Archit Kumar (with Claude Code, brainstorming skill)
**Status:** Draft, pending user review
**Builds on:** `2026-04-29-macro-orchestrator-mvp-design.md` (MVP shipped)
**Goal slice:** Iteration 1 on the working MVP — enrich the image-upload flow with three outputs (restaurants, recipes, groceries), simplify the run-page UI on both flows, and introduce a dual cart in the navbar.

---

## 1. Product Summary

The current MVP exposes two separate flows from the dashboard — Daily Sync (goal-driven food recommendation) and Image-to-Cart (image → grocery cart). Each run currently lands on `/sync/[runId]` showing a static node-pipeline view as the LangGraph FSM advances.

This iteration:

1. **Replaces the node-pipeline view** on both flows with a minimal "cooking" status pill that animates through 3 named states.
2. **Enriches the image flow** so that one upload produces three things: restaurants serving the dish (Food MCP), 1–6 LLM-generated recipe variations, and a grocery cart resolved from the recipe ingredients. After "cooking," the user is shown two CTAs — **Let's Order** and **Let's Cook** — that route to dedicated pages.
3. **Adds a dual cart in the navbar** — Swiggy food cart + Instamart grocery cart, each with its own count badge, drawer, and HITL-gated checkout.

Daily Sync's underlying graph and HITL approval card are unchanged; only its run-page UI is simplified.

---

## 2. Decisions Locked During Brainstorming

| # | Decision | Choice |
|---|---|---|
| Q1 | Scope | **B** — Both flows get simplified UI; only image flow gets the 3-output enrichment |
| Q2 | Recipe variation cards | All 6 cards in the taxonomy — but the **LLM decides per dish** which are viable. Some dishes get 1–2; others get all 6. |
| Q3 | Layout for "Let's Order"/"Let's Cook" | **A** — Choice screen → two dedicated pages. (B and C logged in §10 for future.) |
| Q4 | Cooking-state labels | **B** — Three labeled states: "Tasting the picture" → "Cooking up options" → "Plating up" → "Ready!" |
| Q5 | Where cooking lives | **B** — Minimal `/sync/[runId]` page (stable URL, refreshable, shareable). |
| Q6 | Recipe + ingredients pair layout | **A** — Side-by-side glued pair on desktop, stacked on mobile. |
| Q7 | Pantry cross-reference | **Yes** — Inventory service is queried; ingredients already in pantry render an "in pantry" badge instead of +/-. |
| Q8 | "Let's Order" macro filtering | Show all restaurants serving the dish; tag each item with a macro badge; **"Goal-friendly" sort toggle defaults ON** for users with a `goals` doc. No hard filtering. |

---

## 3. User Journey (End-to-End)

### 3.1 Image flow — "Cook or Order"

```
Dashboard
  │
  │  [Upload food photo] → [Submit]
  ▼
/sync/[runId]  (cooking screen — minimal)
  │
  │  Status pill animates:
  │    "Tasting the picture"  (vision running)
  │    "Cooking up options"   (parallel: recipes + restaurants)
  │    "Plating up"           (assembly + pantry cross-ref)
  │    "Ready!"               (reveals two buttons)
  │
  ├──[Let's Order]──► /sync/[runId]/order  (restaurant cards)
  │                       └─ Add item → 🍱 food cart in navbar
  │                       └─ Checkout 🍱 cart → HITL approval card → place_food_order
  │
  └──[Let's Cook]──► /sync/[runId]/cook    (recipe + ingredients pairs)
                          └─ Per ingredient + → 🛒 grocery cart in navbar
                          └─ "Add all missing" → bulk add to 🛒
                          └─ Checkout 🛒 cart → HITL approval card → instamart checkout
```

### 3.2 Daily Sync — UI simplification only

```
Dashboard
  │  [Get Tonight's Recommendation]
  ▼
/sync/[runId]
  │
  │  Same cooking pill animation (3 states tailored per node):
  │    "Reading your goals"  (assessor)
  │    "Cooking up options"  (fetcher + validator + recommender)
  │    "Plating up"          (proposed order built)
  │    "Ready!"
  │
  ▼
HITL approval card (existing component, unchanged)
  │  [Approve] / [Reject]
  ▼
executor → Swiggy food cart in navbar (now visible system-wide) → place_food_order
```

The graph topology, HITL pause, and `interrupt()` semantics are unchanged for Daily Sync. Only the run-page shell swaps the node-list view for the cooking pill.

---

## 4. Cooking State Labels

Emitted as SSE events from the orchestrator `/api/v1/sync/{run_id}/events` stream:

```json
{"type": "cooking_state", "label": "Tasting the picture", "step": 1, "of": 3}
{"type": "cooking_state", "label": "Cooking up options",  "step": 2, "of": 3}
{"type": "cooking_state", "label": "Plating up",          "step": 3, "of": 3}
{"type": "ready"}
```

Mapping to graph nodes:

| Label | Image flow nodes | Daily Sync nodes |
|---|---|---|
| Tasting the picture | `vision_node` | `intake_assessor` |
| Cooking up options | `recipe_generator` ∥ `restaurant_finder` | `meal_fetcher` → `nutrition_validator` → `recommender` |
| Plating up | `assembler` (pantry cross-ref + cache writes) | proposed-order assembly inside recommender output |

After "Ready!":
- Image flow: cooking pill collapses, two buttons fade in (`Let's Order`, `Let's Cook`).
- Daily Sync: HITL approval card fades in (existing component).

The pill never lingers more than ~10s on the happy path; if it stalls, an error event fires (existing `_drive` error pathway, no change).

---

## 5. Recipe Variation Taxonomy

Six possible variation kinds. The LLM decides which are viable per dish — for a salad, "Pressure-Cooker One-Pot" is silly; for a dal, all six likely apply.

| Kind (enum) | Title shown in UI | Description / when LLM emits it |
|---|---|---|
| `15_min_hack` | 15-min Hack | Bachelor mode: microwave/single burner, store-bought shortcuts (ready masala, canned tomato, paneer cubes). Emit if dish is achievable in ≤20 min with shortcuts. |
| `classic_ghar` | Classic Ghar-Style | Default home recipe, ~30–45 min. **Always emit** — every dish has a baseline. |
| `dhaba_style` | Dhaba / Restaurant-Style | Full-effort version, ~60–90 min, layered tadkas, marination. Emit if there is a meaningfully different "restaurant" preparation. |
| `macro_boost` | Macro-Boosted | Re-engineered for protein (extra paneer / chicken / curd, less oil). Includes a tag like "+18g protein vs Classic." Emit when dish has plausible protein-leverage points. |
| `sattvik_jain` | Sattvik / Jain | No onion-garlic, no root vegetables. Emit if recipe is adaptable; otherwise omit. |
| `pressure_cooker` | Pressure-Cooker One-Pot | Single vessel, 3–4 whistles, low cleanup. Emit if dish suits one-pot cooking. |

### LLM contract

The recipe-generator node calls the LLM with a tool-use schema:

```python
class RecipeVariation(BaseModel):
    kind: Literal["15_min_hack", "classic_ghar", "dhaba_style",
                  "macro_boost", "sattvik_jain", "pressure_cooker"]
    title: str
    summary: str          # 1-line "what to do"
    time_min: int
    instructions: list[str]
    ingredients: list[RecipeIngredient]   # name, qty_value, qty_unit
    macros: MacroSummary | None           # estimated per serving (mandatory for macro_boost)
    notes: str | None                     # optional regional tag, e.g., "Punjabi-style"

class RecipeBundle(BaseModel):
    dish_name: str
    variations: list[RecipeVariation]    # 1–6 items, LLM-decided
```

`classic_ghar` is mandatory in the response; the prompt enforces this. All others are optional.

### Caching

`(dish_name, variation_kind)` → recipe blob, 24h TTL in a new `recipe_cache` Mongo collection (parallels `nutrition_cache`).

---

## 6. Backend Architecture

### 6.1 New LangGraph: `cook_or_order`

Replaces the existing `image_to_cart` graph entirely. Lives at `apps/orchestrator/app/graphs/cook_or_order.py`.

```
START
  │
  ▼
vision_node ───► extracts dish_name, ingredients[]
  │
  ├────────────────────┐
  ▼                    ▼
recipe_generator      restaurant_finder
  │                    │
  └────────┬───────────┘
           ▼
       assembler ────► pantry cross-ref via inventory service
           │           ► writes to recipe_cache + restaurant_results
           ▼
         END
```

- **No in-graph HITL.** The graph runs to completion and emits a `ready` event. HITL re-emerges at cart checkout (see §6.3).
- **Parallel branches** use LangGraph's standard parallel-edge pattern; both must complete before `assembler` runs.
- **Mongo checkpointing** preserved (run is resumable if process dies).

### 6.2 New / changed nodes

| Node | File | Responsibility |
|---|---|---|
| `vision_node` | `app/graphs/nodes/vision.py` | Single LLM call: image → `{dish_name, ingredients[]}`. Replaces today's `ingredient_extractor` (which only emitted ingredients). |
| `recipe_generator` | `app/graphs/nodes/recipe_generator.py` | LLM tool-use → `RecipeBundle`. Cache lookup first by `dish_name`. |
| `restaurant_finder` | `app/graphs/nodes/restaurant_finder.py` | `MCPCommerceClient.search_restaurants(query=dish_name)` + `list_menu` for top N. Returns ranked `MealCandidate[]`. |
| `assembler` | `app/graphs/nodes/assembler.py` | Cross-references each recipe ingredient against `pantry_items` (HTTP call to inventory service); tags `in_pantry: bool`. Persists results to `runs.results` for the dedicated pages to fetch. |

### 6.3 New REST endpoints (orchestrator)

All require `Authorization: Bearer <Clerk JWT>`. All responses include the user's `user_id` from the JWT and never accept it from the body.

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/api/v1/image-flow` | Start a `cook_or_order` run. Body: `{image_b64, mime_type}`. Returns `{run_id}`. |
| `GET` | `/api/v1/sync/{run_id}/results` | Fetch assembled state for `/order` and `/cook` pages. Returns `{dish_name, restaurants[], recipes[], pantry_map}`. 404 if run not yet `ready`. |
| `POST` | `/api/v1/cart/food/add` | Body: `{run_id, restaurant_id, item_id, qty}`. Enforces single-restaurant + ₹1000 constraint. |
| `POST` | `/api/v1/cart/food/remove` | Body: `{item_id, qty}` (qty defaults to all). |
| `GET` | `/api/v1/cart/food` | Returns cart state for navbar drawer. |
| `POST` | `/api/v1/cart/food/checkout` | Triggers HITL approval flow; returns `proposed_order_id`. Reuses existing approval pattern. |
| `POST` | `/api/v1/cart/grocery/add` | Body: `{recipe_id, ingredient_text, qty}`. Backend resolves ingredient text → best-fit Instamart SKU (reuses existing procurement LLM call). Returns `{sku_id, current_qty}`. |
| `POST` | `/api/v1/cart/grocery/remove` | Body: `{sku_id, qty}`. |
| `POST` | `/api/v1/cart/grocery/add-all-missing` | Body: `{run_id, recipe_id}`. Bulk-adds every ingredient not in pantry. |
| `GET` | `/api/v1/cart/grocery` | Returns cart state for navbar drawer. |
| `POST` | `/api/v1/cart/grocery/checkout` | Triggers HITL approval; returns `proposed_order_id`. |

### 6.4 Data model additions

New collections:

- **`food_carts`** — `{user_id, restaurant_id, lines: [{item_id, name, qty, price}], total_inr, updated_at}`. Single doc per user (cart is restaurant-bound; switching restaurants flushes lines after a confirmation surface in the UI).
- **`grocery_carts`** — `{user_id, lines: [{sku_id, name, qty, source_recipe_id?, price}], total_inr, updated_at}`. Single doc per user; multi-source.
- **`recipe_cache`** — `{key: sha256(dish_name), dish_name, bundle: RecipeBundle, created_at}` with 24h TTL index.

Changes to existing collections:

- **`orchestration_runs`** — adds `results: {dish_name, restaurants[], recipes[], pantry_map}` (only populated on `cook_or_order` graph completion). Existing Daily Sync runs are unaffected.

### 6.5 Pantry cross-reference

In `assembler`:

```python
pantry = await inventory_client.list_pantry(user_id)
pantry_names = {p.name.strip().lower() for p in pantry if p.qty > 0}
for recipe in bundle.variations:
    for ing in recipe.ingredients:
        ing.in_pantry = ing.name.strip().lower() in pantry_names
```

Inventory service exposes `GET /api/v1/pantry` already; orchestrator gains a thin `InventoryClient` (Clerk JWT forwarded as service-to-service). **Match is case-insensitive equality** on canonical names — not substring, to avoid false positives like "tomato sauce" matching a "tomato" requirement. The recipe-generator prompt is updated to emit canonical short names for ingredients (e.g., "tomato" not "ripe tomatoes"); the pantry service already stores canonical names. Embedding-based fuzzy match is a future iteration if false-negatives are noisy.

### 6.6 HITL preservation

Both checkout endpoints (`/cart/food/checkout` and `/cart/grocery/checkout`) preserve the existing HITL approval pattern, but **without using a LangGraph graph** — checkout is a simple two-step backend flow, not a stateful FSM:

1. Backend creates a `proposed_order` doc and clears the source cart's lines.
2. SSE event `{type: "awaiting_hitl", proposed_order_id, kind}` is published on a per-user channel (not per-run, since carts span runs).
3. Frontend HITL approval card subscribes to user-channel SSE.
4. User clicks Approve → `POST /proposed-orders/{id}/approve` → backend calls the corresponding MCP method directly (`place_food_order` or `instamart.checkout`) and writes the resulting `order` doc.

This is a simplification from today's Daily Sync model where the executor is a graph node and `interrupt()` pauses the FSM. For checkout, no FSM is needed — there are exactly two states (proposed, placed) and no branching. Today's Daily Sync HITL is unchanged.

The SSE bus needs one extension: the existing per-run `SSEBus` gains a `subscribe_user(user_id)` method alongside `subscribe(run_id)`.

---

## 7. Frontend Architecture

### 7.1 Routes

| Route | Purpose | Notes |
|---|---|---|
| `/dashboard` | Entry — two cards (Daily Sync, Cook or Order); recent runs list | Image dropzone moves out of a separate page and onto this dashboard card. No node-list embedded anywhere. |
| `/sync/[runId]` | Minimal cooking screen | Replaces today's node-list view. SSE consumer renders cooking pill + final state (HITL card for Daily Sync; two buttons for image flow). |
| `/sync/[runId]/order` | "Let's Order" results | Restaurant cards in a single row (desktop) or stacked (mobile). Macro badges + "Goal-friendly" sort toggle. |
| `/sync/[runId]/cook` | "Let's Cook" results | Recipe + ingredients pairs (side-by-side glued on desktop, stacked on mobile). |

### 7.2 Components — new

| Component | File | Replaces / Adds |
|---|---|---|
| `<CookingPill>` | `components/CookingPill.tsx` | Replaces `SyncEventStream` for the image flow; shown alongside it on Daily Sync until that's also migrated. |
| `<ChoiceScreen>` | `components/ChoiceScreen.tsx` | Two-button reveal after `ready` event. |
| `<RestaurantCard>` | `components/RestaurantCard.tsx` | Used on `/order` page. |
| `<RecipeCard>` | `components/RecipeCard.tsx` | Collapsed = summary, expanded = full instructions. Owns expand/collapse state. |
| `<IngredientsCard>` | `components/IngredientsCard.tsx` | Glued to its `<RecipeCard>` sibling via shared parent flex container. Renders `<IngredientRow>`s. |
| `<IngredientRow>` | `components/IngredientRow.tsx` | `[name] [qty]  [- count +]` or `[name] [qty]  [in pantry ✓]`. Optimistic update on click; rolls back on API error. |
| `<NavCart>` | `components/NavCart.tsx` | Shared cart icon component; rendered twice in navbar (food + grocery). Click → `<CartDrawer>`. |
| `<CartDrawer>` | `components/CartDrawer.tsx` | Slides in from right; line items, totals, [Checkout] button. |

### 7.3 Components — changed

- **`<HITLApprovalCard>`** — extended to listen to user-channel SSE in addition to run-channel SSE. Same render contract.
- **`<SyncEventStream>`** — deleted from `/sync/[runId]` shell. Code retained for one release in case we need to debug, then removed.

### 7.4 Recipe + ingredients sticky-attach mechanics

```
┌─────────────────────────────────────┬──────────────────────────┐
│  RecipeCard (60%)                   │  IngredientsCard (40%)   │
│  ─────────────────                  │  ─────────────────       │
│  [▶] Classic Ghar-Style · 40 min    │  [Add all missing]       │
│  Punjabi tomato base, slow-cooked.. │                          │
│  (collapsed = summary only)         │  Onion       2 medium    │
│                                     │  ✓ in pantry             │
│                                     │                          │
│                                     │  Paneer      200g        │
│                                     │  [-] 1 [+]               │
│                                     │                          │
│                                     │  Tomato      4 large     │
│                                     │  [-] 0 [+]               │
└─────────────────────────────────────┴──────────────────────────┘
```

When the user clicks the recipe card to expand:

```
┌─────────────────────────────────────┬──────────────────────────┐
│  RecipeCard (60%)  EXPANDED         │  IngredientsCard (40%)   │
│  ─────────────────                  │  ─────────────────       │
│  [▼] Classic Ghar-Style · 40 min    │  [Add all missing]       │
│                                     │                          │
│  Step 1. Sauté onions until..       │  Onion       2 medium    │
│  Step 2. Add ginger-garlic..        │  ✓ in pantry             │
│  Step 3. Tomato base, simmer..      │                          │
│  Step 4. ...                        │  Paneer      200g        │
│  Step 5. ...                        │  [-] 1 [+]               │
│                                     │                          │
│                                     │  Tomato      4 large     │
│                                     │  [-] 0 [+]               │
│                                     │                          │
│                                     │  (scrolls internally if  │
│                                     │   recipe is taller)      │
└─────────────────────────────────────┴──────────────────────────┘
```

- The pair sits in a CSS Grid row (`grid-template-columns: 60fr 40fr`); the row's height is dictated by the taller of the two children.
- Expanding the recipe card grows its content height → row grows → ingredients card grows to match (with internal scroll if ingredients list is shorter than recipe).
- On mobile (`<md`), the grid collapses to a single column. Ingredients card sits below recipe card; both are full-width and grow naturally.

### 7.5 Dual cart in navbar

```
┌──────────────────────────────────────────────────────────────┐
│  Macro-Orchestrator    [Dashboard] [Pantry]      🍱 2  🛒 5  │
└──────────────────────────────────────────────────────────────┘
                                                  │     │
                                          food cart   grocery cart
                                                  │     │
                                                  ▼     ▼
                                          drawer slides in from right
```

- Both icons always visible once user is authenticated (badge shows 0 if empty).
- Food cart drawer surfaces the **single-restaurant constraint** at the top: "All items must be from {restaurant_name}." Adding from a 2nd restaurant triggers a confirm dialog: "This will clear your current cart from {old}. Continue?"
- Both drawers' [Checkout] buttons trigger HITL via the user-channel SSE.

### 7.6 "Goal-friendly" sort toggle on `/order`

```
[All restaurants for "Butter Chicken"]              [⚙] Goal-friendly ●
                                                        (defaults ON)
```

When ON: items are sorted ascending by `|estimated_calories - remaining_calories|` and items whose calories exceed `remaining_calories` are pushed to the bottom (still visible). The existing nutrition estimator + `nutrition_cache` provide the per-item macros; no new external call.

When OFF: items sorted by Swiggy's relevance order (mock fixture order today; real MCP ranking later).

Toggle is OFF by default for users who haven't completed onboarding (no `goals` doc).

**Where `remaining_calories` comes from for image-flow runs:** Daily Sync's `intake_assessor` populates `remaining_macros` in the run state. Image-flow runs don't traverse the assessor, so the `/order` page calls a new lightweight `GET /api/v1/macros/remaining` endpoint that runs the same intake-summing logic on demand and returns `{remaining_calories, remaining_protein_g}`. Cached client-side for the duration of the page view.

---

## 8. SSE Event Contract

Run-scoped channel `/api/v1/sync/{run_id}/events`:

```json
{"type": "cooking_state", "label": "Tasting the picture", "step": 1, "of": 3}
{"type": "cooking_state", "label": "Cooking up options",  "step": 2, "of": 3}
{"type": "cooking_state", "label": "Plating up",          "step": 3, "of": 3}
{"type": "ready"}                                         // image flow only
{"type": "awaiting_hitl", "proposed_order_id": "..."}     // daily sync only
{"type": "error", "message": "..."}
{"type": "done"}
```

User-scoped channel `/api/v1/users/me/events` (new):

```json
{"type": "cart_updated", "cart_kind": "food",    "count": 2, "total_inr": 480}
{"type": "cart_updated", "cart_kind": "grocery", "count": 5, "total_inr": 920}
{"type": "awaiting_hitl", "proposed_order_id": "...", "kind": "food"}
{"type": "order_placed", "order_id": "..."}
```

`cart_updated` lets the navbar badges update without polling.

---

## 9. Test Plan

| Layer | Test | What it covers |
|---|---|---|
| Unit | `vision_node` returns `{dish_name, ingredients[]}` from a fixture image | Replaces existing `ingredient_extractor` test |
| Unit | `recipe_generator` prompt enforces `classic_ghar` always present | LLM contract guard |
| Unit | `recipe_generator` honors LLM viability filter (input mock returns 2 variations → output has 2) | Variable-length output handling |
| Unit | `restaurant_finder` uses dish_name as MCP query | Replaces today's hardcoded `"protein"` query |
| Unit | `assembler` tags `in_pantry` correctly given fixture pantry | Cross-reference correctness |
| Unit | `cart/food/add` rejects 2nd restaurant without explicit flush flag | Single-restaurant constraint |
| Unit | `cart/food/add` rejects line that pushes total > ₹1000 | ₹1000 cap |
| Unit | `cart/grocery/add` resolves ingredient text → SKU and increments correctly | Reuses procurement LLM mapping |
| Integration | Full `cook_or_order` graph from image input → `runs.results` populated | E2E happy path |
| Integration | SSE events fire in order (3× cooking_state → ready) for image flow | UX state-machine |
| Integration | Daily Sync still produces `awaiting_hitl` event | Regression — existing graph untouched |
| E2E (Playwright) | Upload → cooking pill → choice screen → "Let's Cook" → expand recipe → +/- adds to navbar cart | Frontend wiring |
| E2E (Playwright) | "Let's Order" → add to food cart → checkout → HITL approval → mocked order placed | Frontend wiring |
| E2E (Playwright) | Navbar cart badges update on add/remove without page refresh | User-channel SSE |

---

## 10. Logged Alternatives (For Future Reference)

These were considered and rejected for this iteration but kept here so they're easy to revisit.

### 10.1 Layout B — Combined results page (two rows)
Single `/sync/[runId]/results` page with restaurants in row 1 and recipes in row 2; the two CTAs scroll-anchor to the section. Pro: one URL, see-everything-at-once. Con: information-dense; hard to make either side feel premium. **Revisit if** users complain about clicking "Let's Cook" then wanting to compare order prices.

### 10.2 Layout C — Tab toggle (Order | Cook)
One `/sync/[runId]/results` page with a sticky tab switcher; both pre-fetched. Pro: best A/B feel; deep-linkable to a tab. Con: more frontend complexity; weaker visual focus per mode. **Revisit if** users complain about navigation friction in Layout A.

Both alternatives use the **same backend** (parallel pre-fetch in `cook_or_order` graph), so the swap is purely a frontend change.

---

## 11. Out of Scope

- **Real Swiggy MCP swap** — still on `MockMCPClient`; the new endpoints route through `MCPCommerceClient` so the flip remains a config change.
- **Multi-language UI** — recipe text and state labels are English (with Indian-context vocabulary like "ghar," "dhaba"). Hindi/regional UI is a future iteration.
- **Voice or chat surface** — out of scope; this iteration is pure web UI.
- **Recipe rating, save-for-later, recipe sharing** — future iteration.
- **Pantry deduction on cook completion** — cooking a recipe doesn't yet decrement pantry items; that's a future "I cooked this" action.
- **Daily nudge cron** — still gated on onboarding capturing `email_primary`; unchanged.

---

## 12. Migration Notes

- `image_to_cart` graph is **deleted**. Any in-flight runs at deploy time will fail their next checkpoint resume — acceptable since this is pre-prod traffic. The fixture user has no in-flight image-to-cart runs to preserve.
- `procurement` and `cart_builder` nodes are **deleted**. Their LLM-mapping logic for "ingredient text → Instamart SKU" is **extracted** into a reusable function used by `/cart/grocery/add` (no longer a graph node).
- `IngredientExtractor` is **renamed** to `vision_node` and extended to also extract `dish_name`. Existing tests are updated.
- `MealFetcher`'s hardcoded `query="protein"` becomes parameterizable; Daily Sync still passes `"protein"`, image flow's new `restaurant_finder` passes `dish_name`.

---

## 13. Acceptance Criteria

- [ ] Uploading a food image and clicking submit lands on `/sync/[runId]` showing the cooking pill (no node list).
- [ ] The pill animates through "Tasting the picture" → "Cooking up options" → "Plating up" → "Ready!" within ~10s on the happy path.
- [ ] Two buttons appear after "Ready!" — "Let's Order" and "Let's Cook."
- [ ] "Let's Order" shows ≥1 restaurant card serving the identified dish, with macro badges and a Goal-friendly toggle.
- [ ] "Let's Cook" shows 1–6 recipe cards (LLM-decided count), each with a glued ingredients card.
- [ ] Clicking a recipe card expands it; the ingredients card grows to match.
- [ ] Clicking + on an ingredient adds it to the navbar grocery cart (badge updates without page refresh).
- [ ] Ingredients already in pantry render an "in pantry" badge instead of +/-.
- [ ] Both navbar cart drawers open on click and show line items.
- [ ] Both checkouts trigger HITL approval and place mocked orders successfully.
- [ ] Daily Sync runs still produce HITL approval cards on `/sync/[runId]` (regression check).
- [ ] All existing tests still pass; new tests in §9 added and green.
