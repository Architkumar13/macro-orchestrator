from datetime import datetime

from app.domain.types import GoalsDoc, MealCandidate, MenuItem


def test_goals_default_updated_at():
    g = GoalsDoc(user_id="u1", protein_g=160, calories_max=2000)
    assert isinstance(g.updated_at, datetime)


def test_meal_candidate_constructable():
    item = MenuItem(
        id="i1", restaurant_id="r1", name="Test", description="d", price_inr=100
    )
    m = MealCandidate(restaurant_id="r1", restaurant_name="R", item=item)
    assert m.nutrition_unverified is False
