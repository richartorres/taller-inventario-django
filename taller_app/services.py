from decimal import Decimal
from django.core.exceptions import ValidationError
from django.db import transaction
from .models import Part, StockMovement


@transaction.atomic
def register_stock_movement(
    *,
    part: Part,
    movement_type: str,
    quantity: int,
    unit_price: Decimal | None = None,
    update_part_cost: bool = True,
    note: str = "",
) -> StockMovement:
    if quantity <= 0:
        raise ValidationError("La cantidad debe ser mayor que 0.")

    locked_part = Part.objects.select_for_update().get(pk=part.pk)

    if movement_type == StockMovement.MovementType.IN:
        applied_price = unit_price if unit_price is not None else locked_part.cost_price
        if applied_price < 0:
            raise ValidationError("El costo unitario no puede ser negativo.")

        locked_part.stock += quantity
        fields_to_update = ["stock"]

        if update_part_cost and unit_price is not None:
            locked_part.cost_price = applied_price
            fields_to_update.append("cost_price")

        locked_part.save(update_fields=fields_to_update)
        applied_cost = applied_price

    elif movement_type == StockMovement.MovementType.OUT:
        if quantity > locked_part.stock:
            raise ValidationError(
                f"Stock insuficiente para {locked_part.sku}: disponible {locked_part.stock} und., solicitado {quantity} und."
            )
        applied_price = unit_price if unit_price is not None else locked_part.price
        if applied_price < 0:
            raise ValidationError("El precio de venta no puede ser negativo.")

        locked_part.stock -= quantity
        locked_part.save(update_fields=["stock"])
        applied_cost = locked_part.cost_price
    else:
        raise ValidationError("Tipo de movimiento no válido.")

    return StockMovement.objects.create(
        part=locked_part,
        movement_type=movement_type,
        quantity=quantity,
        unit_price=applied_price,
        unit_cost=applied_cost,
        note=note.strip(),
    )


@transaction.atomic
def update_stock_movement_pricing(
    *,
    movement: StockMovement,
    unit_price: Decimal,
    update_part_cost: bool = False,
    note: str = "",
) -> StockMovement:
    if unit_price < 0:
        raise ValidationError("El valor unitario no puede ser negativo.")

    locked_movement = StockMovement.objects.select_for_update().select_related("part").get(pk=movement.pk)
    locked_movement.unit_price = unit_price
    locked_movement.note = note.strip()

    if locked_movement.movement_type == StockMovement.MovementType.IN:
        locked_movement.unit_cost = unit_price
        if update_part_cost:
            part = locked_movement.part
            part.cost_price = unit_price
            part.save(update_fields=["cost_price"])

    locked_movement.save(update_fields=["unit_price", "unit_cost", "note"])
    return locked_movement