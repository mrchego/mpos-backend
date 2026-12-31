from django.db import transaction

from lrb.branches.models import Branch
from lrb.core.exceptions import AppValidationError
from lrb.core.quantity import validate_quantity
from lrb.inventory.models import MovementType, RawMaterial, StockItem
from lrb.inventory.services.post_stock_movement import post_stock_movement
from lrb.transfers.models import StockTransfer, StockTransferLine


@transaction.atomic
def create_stock_transfer(*, company, from_branch, to_branch_id, lines, note="", user=None):
    """Move raw materials between two branches. Every line succeeds or none does.

    `lines` is a list of (raw_material_id, quantity).
    """
    to_branch = Branch.objects.filter(pk=to_branch_id, company=company, is_active=True).first()
    if to_branch is None or to_branch.pk == from_branch.pk:
        raise AppValidationError(message="Choose another active branch.", field="to_branch_id")
    if not lines:
        raise AppValidationError(message="Add at least one item.", field="lines")
    ids = [str(material_id) for material_id, _ in lines]
    if len(ids) != len(set(ids)):
        raise AppValidationError(message="Each item can appear only once.", field="lines")

    pairs = []
    for material_id, quantity in lines:
        source = RawMaterial.objects.filter(
            pk=material_id, company=company, branch=from_branch, is_active=True
        ).first()
        if source is None:
            raise AppValidationError(message="Raw material not found.", field="lines")
        target = (
            RawMaterial.objects.select_related("stock_item")
            .filter(company=company, branch=to_branch, name__iexact=source.name, is_active=True)
            .first()
        )
        if target is None:
            raise AppValidationError(
                message=f"Create '{source.name}' in {to_branch.name} first.", field="lines"
            )
        if target.stock_item.unit != source.unit:
            raise AppValidationError(
                message=f"'{source.name}' uses a different unit in {to_branch.name}.",
                field="lines",
            )
        pairs.append((source, target, validate_quantity(value=quantity, field="quantity")))

    # Lock every row in one fixed order, so two opposite transfers cannot deadlock.
    item_ids = [m.stock_item_id for source, target, _ in pairs for m in (source, target)]
    list(StockItem.objects.select_for_update().filter(pk__in=item_ids).order_by("pk"))

    transfer = StockTransfer.objects.create(
        company=company,
        from_branch=from_branch,
        to_branch=to_branch,
        note=(note or "").strip(),
        created_by=user,
    )
    common = {
        "company_id": str(company.pk),
        "reference_type": "stock_transfer",
        "reference_id": transfer.pk,
        "note": transfer.note,
        "user": user,
    }
    for source, target, quantity in pairs:
        out = post_stock_movement(
            branch_id=str(from_branch.pk),
            stock_item_id=str(source.stock_item_id),
            movement_type=MovementType.TRANSFER_OUT,
            quantity=quantity,
            **common,
        )
        post_stock_movement(
            branch_id=str(to_branch.pk),
            stock_item_id=str(target.stock_item_id),
            movement_type=MovementType.TRANSFER_IN,
            quantity=quantity,
            unit_cost=out.unit_cost,
            **common,
        )
        StockTransferLine.objects.create(
            transfer=transfer,
            source_material=source,
            destination_material=target,
            quantity=quantity,
            unit_cost=out.unit_cost,
        )
    return transfer
