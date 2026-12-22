"""DB tests. Fixtures (company, branch, other_branch, user) come from conftest.py next to
this file, which builds a real per-company schema through the project's own services."""
from datetime import timedelta
from decimal import Decimal as D

import pytest
from django.utils import timezone

from lrb.core.clock.ranges import DateRange
from lrb.core.exceptions import AppValidationError, BusinessRuleViolationError
from lrb.inventory.models import MovementType, StockMovement
from lrb.inventory.selectors.get_inventory_report import get_inventory_report
from lrb.inventory.selectors.list_raw_materials import list_raw_materials
from lrb.inventory.services.adjust_raw_material_stock import (
    StockAdjustmentKind,
    adjust_raw_material_stock,
)
from lrb.inventory.services.create_raw_material import create_raw_material
from lrb.inventory.services.create_raw_material_category import create_raw_material_category
from lrb.inventory.services.delete_raw_material import delete_raw_material
from lrb.inventory.services.post_stock_movement import post_stock_movement
from lrb.inventory.services.reverse_stock_movement import reverse_stock_movement
from lrb.inventory.services.update_raw_material import update_raw_material

pytestmark = pytest.mark.django_db


@pytest.fixture
def milk(company, branch, user):
    return create_raw_material(
        company=company, branch=branch, name="Milk", code="MLK", unit="ml",
        buying_price=D("0.12"), opening_quantity=D(1000), user=user,
    )


def ids(company, branch):
    return {"company_id": str(company.pk), "branch_id": str(branch.pk)}


def test_create_posts_opening_stock_at_buying_price(milk):
    assert milk.stock_item.quantity_on_hand == D(1000)
    assert milk.stock_item.average_cost == D("0.12")
    move = StockMovement.objects.get(stock_item=milk.stock_item)
    assert move.movement_type == MovementType.OPENING and move.quantity_after == D(1000)


def test_purchase_moves_average_cost(company, branch, milk):
    post_stock_movement(
        **ids(company, branch), stock_item_id=milk.stock_item_id,
        movement_type=MovementType.PURCHASE, quantity=1000, unit_cost="0.14",
    )
    milk.stock_item.refresh_from_db()
    assert milk.stock_item.quantity_on_hand == D(2000)
    assert milk.stock_item.average_cost == D("0.130000")


def test_usage_is_costed_at_average_and_cannot_choose_cost(company, branch, milk):
    move = post_stock_movement(
        **ids(company, branch), stock_item_id=milk.stock_item_id,
        movement_type=MovementType.USAGE, quantity=400, unit_cost="999",
    )
    assert move.quantity == D(-400) and move.unit_cost == D("0.120000")
    assert move.quantity_after == D(600)


def test_african_tea_three_ingredients_decrease_together(company, branch, user):
    mats = {
        c: create_raw_material(company=company, branch=branch, name=n, code=c, unit=u,
                               buying_price=p, opening_quantity=q, user=user)
        for c, n, u, p, q in [("MLK", "Milk", "ml", "0.12", 5000), ("WTR", "Water", "ml", "0.01", 5000),
                              ("TEA", "Tea leaves", "g", "0.50", 500)]
    }
    for code, qty in (("MLK", 400), ("WTR", 100), ("TEA", 2)):
        post_stock_movement(**ids(company, branch), stock_item_id=mats[code].stock_item_id,
                            movement_type=MovementType.USAGE, quantity=qty)
    on_hand = {c: m.stock_item.__class__.objects.get(pk=m.stock_item_id).quantity_on_hand for c, m in mats.items()}
    assert on_hand == {"MLK": D(4600), "WTR": D(4900), "TEA": D(498)}


def test_cannot_sell_more_than_we_have(company, branch, milk):
    with pytest.raises(BusinessRuleViolationError) as e:
        post_stock_movement(**ids(company, branch), stock_item_id=milk.stock_item_id,
                            movement_type=MovementType.USAGE, quantity=1001)
    assert "Not enough stock" in e.value.message
    milk.stock_item.refresh_from_db()
    assert milk.stock_item.quantity_on_hand == D(1000)  # nothing half-written


def test_negative_stock_only_when_the_caller_allows_it(company, branch, milk):
    post_stock_movement(**ids(company, branch), stock_item_id=milk.stock_item_id,
                        movement_type=MovementType.USAGE, quantity=1500, allow_negative=True)
    milk.stock_item.refresh_from_db()
    assert milk.stock_item.quantity_on_hand == D(-500)


def test_other_branch_or_company_cannot_touch_the_stock(company, branch, other_branch, milk):
    other = other_branch
    with pytest.raises(AppValidationError):
        post_stock_movement(company_id=str(company.pk), branch_id=str(other.pk),
                            stock_item_id=milk.stock_item_id,
                            movement_type=MovementType.USAGE, quantity=1)
    with pytest.raises(AppValidationError):
        post_stock_movement(company_id="00000000-0000-0000-0000-000000000000",
                            branch_id=str(branch.pk), stock_item_id=milk.stock_item_id,
                            movement_type=MovementType.USAGE, quantity=1)


def test_future_dated_movement_is_refused(company, branch, milk):
    with pytest.raises(AppValidationError):
        post_stock_movement(**ids(company, branch), stock_item_id=milk.stock_item_id,
                            movement_type=MovementType.ADDITION, quantity=1,
                            occurred_at=timezone.now() + timedelta(days=1))


def test_ledger_rows_cannot_be_edited_or_deleted(milk):
    move = StockMovement.objects.get(stock_item=milk.stock_item)
    move.note = "tampered"
    with pytest.raises(BusinessRuleViolationError):
        move.save()
    with pytest.raises(BusinessRuleViolationError):
        move.delete()


def test_reversal_restores_stock_once_and_never_twice(company, branch, user, milk):
    sale = post_stock_movement(**ids(company, branch), stock_item_id=milk.stock_item_id,
                               movement_type=MovementType.USAGE, quantity=400)
    undo = reverse_stock_movement(movement_id=str(sale.pk), note="order voided", user=user,
                                  **ids(company, branch))
    milk.stock_item.refresh_from_db()
    assert milk.stock_item.quantity_on_hand == D(1000)
    assert undo.movement_type == MovementType.REVERSAL and undo.quantity == D(400)
    with pytest.raises(BusinessRuleViolationError):
        reverse_stock_movement(movement_id=str(sale.pk), note="again", **ids(company, branch))
    with pytest.raises(BusinessRuleViolationError):
        reverse_stock_movement(movement_id=str(undo.pk), note="undo undo", **ids(company, branch))


def test_adjustments_need_a_reason(company, branch, milk):
    with pytest.raises(AppValidationError):
        adjust_raw_material_stock(raw_material_id=str(milk.pk), kind=StockAdjustmentKind.WASTAGE,
                                  quantity=50, note="  ", **ids(company, branch))
    move = adjust_raw_material_stock(raw_material_id=str(milk.pk), kind=StockAdjustmentKind.WASTAGE,
                                     quantity=50, note="spilled", **ids(company, branch))
    assert move.movement_type == MovementType.WASTAGE and move.quantity == D(-50)


def test_unit_and_delete_rules_protect_history(company, branch, milk):
    with pytest.raises(BusinessRuleViolationError):
        update_raw_material(raw_material_id=str(milk.pk), unit="l", **ids(company, branch))
    with pytest.raises(BusinessRuleViolationError):
        delete_raw_material(raw_material_id=str(milk.pk), **ids(company, branch))


def test_unused_material_can_change_unit_and_be_deleted(company, branch):
    sugar = create_raw_material(company=company, branch=branch, name="Sugar", code="SGR", unit="g")
    update_raw_material(raw_material_id=str(sugar.pk), unit="kg", **ids(company, branch))
    sugar.stock_item.refresh_from_db()
    assert sugar.stock_item.unit == "kg"
    assert delete_raw_material(raw_material_id=str(sugar.pk), **ids(company, branch)) is True


def test_duplicate_code_and_name_are_friendly_errors(company, branch, milk):
    with pytest.raises(BusinessRuleViolationError):
        create_raw_material(company=company, branch=branch, name="Other", code="MLK", unit="ml")
    with pytest.raises(BusinessRuleViolationError):
        create_raw_material(company=company, branch=branch, name="MILK", code="X1", unit="ml")


def test_category_is_company_scoped_and_blocks_delete_while_used(company, branch):
    from lrb.inventory.services.delete_raw_material_category import delete_raw_material_category
    cat = create_raw_material_category(company=company, name="Dairy")
    create_raw_material(company=company, branch=branch, name="Milk", code="M", unit="ml",
                        category_id=str(cat.pk))
    with pytest.raises(BusinessRuleViolationError):
        delete_raw_material_category(category_id=str(cat.pk), company_id=str(company.pk))


def test_low_stock_filter_ignores_materials_without_a_reorder_level(company, branch, user):
    create_raw_material(company=company, branch=branch, name="Low", code="L", unit="g",
                        reorder_level=10, opening_quantity=5, user=user)
    create_raw_material(company=company, branch=branch, name="Fine", code="F", unit="g",
                        reorder_level=10, opening_quantity=50, user=user)
    create_raw_material(company=company, branch=branch, name="NoAlert", code="N", unit="g")
    items, total = list_raw_materials(**ids(company, branch), low_stock_only=True)
    assert [i.name for i in items] == ["Low"] and total == 1


def test_inventory_report_adds_up_and_counts_a_void_against_usage(company, branch, user, milk):
    today = timezone.now().date()
    kw = ids(company, branch)
    post_stock_movement(**kw, stock_item_id=milk.stock_item_id,
                        movement_type=MovementType.PURCHASE, quantity=500, unit_cost="0.12")
    post_stock_movement(**kw, stock_item_id=milk.stock_item_id,
                        movement_type=MovementType.ADDITION, quantity=100)
    post_stock_movement(**kw, stock_item_id=milk.stock_item_id,
                        movement_type=MovementType.WASTAGE, quantity=50, note="spill")
    sale = post_stock_movement(**kw, stock_item_id=milk.stock_item_id,
                               movement_type=MovementType.USAGE, quantity=400)
    voided = post_stock_movement(**kw, stock_item_id=milk.stock_item_id,
                                 movement_type=MovementType.USAGE, quantity=100)
    reverse_stock_movement(movement_id=str(voided.pk), note="void", **kw)

    (row,) = get_inventory_report(**kw, period=DateRange(today - timedelta(days=1), today))
    # the opening stock was posted today too, so it is an "addition" inside the period
    assert row["opening"] == D(0)
    assert row["purchases"] == D(500)
    assert row["additions"] == D(1100)           # 1000 opening + 100 manual
    assert row["subtractions"] == D(50)
    assert row["usage"] == D(400)                # the voided 100 is taken back out
    assert row["closing"] == D(1150)
    assert row["opening"] + row["purchases"] + row["additions"] - row["subtractions"] - row["usage"] == row["closing"]

    # a period that ENDS yesterday sees none of it, and reports opening = closing = 0
    (past,) = get_inventory_report(**kw, period=DateRange(None, today - timedelta(days=1)))
    assert past["closing"] == D(0) and past["usage"] == D(0)
    # a period that starts tomorrow: everything is opening
    (future,) = get_inventory_report(**kw, period=DateRange(today + timedelta(days=1), None))
    assert future["opening"] == D(1150) and future["closing"] == D(1150)
