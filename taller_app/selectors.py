from datetime import datetime, timedelta
from decimal import Decimal
from django.db.models import Count, DecimalField, ExpressionWrapper, F, Q, Sum, Value
from django.db.models.functions import Coalesce, TruncMonth, TruncYear
from django.utils import timezone
from .models import Category, Part, StockMovement

MONEY_FIELD = DecimalField(max_digits=14, decimal_places=2)


def get_filtered_parts(*, query: str = "", category_id: str = "", low_stock_only: bool = False):
    parts = Part.objects.select_related("category").all()

    clean_query = query.strip()
    if clean_query:
        parts = parts.filter(Q(name__icontains=clean_query) | Q(sku__icontains=clean_query))

    if category_id.strip().isdigit():
        parts = parts.filter(category_id=int(category_id.strip()))

    if low_stock_only:
        parts = parts.filter(stock__lte=F("min_stock"))

    return parts


def get_inventory_summary(parts_queryset):
    sale_value_expr = ExpressionWrapper(F("price") * F("stock"), output_field=MONEY_FIELD)
    cost_value_expr = ExpressionWrapper(F("cost_price") * F("stock"), output_field=MONEY_FIELD)

    return parts_queryset.aggregate(
        total_parts=Count("id"),
        total_units=Coalesce(Sum("stock"), 0),
        low_stock_count=Count("id", filter=Q(stock__lte=F("min_stock"))),
        estimated_value=Coalesce(Sum(sale_value_expr), Value(Decimal("0.00"), output_field=MONEY_FIELD)),
        estimated_cost=Coalesce(Sum(cost_value_expr), Value(Decimal("0.00"), output_field=MONEY_FIELD)),
    )


def get_categories_with_counts():
    return Category.objects.annotate(parts_count=Count("parts")).order_by("name")


def get_part_movements(*, part: Part, movement_type: str = "", limit: int = 25):
    movements = part.movements.all()
    if movement_type in {StockMovement.MovementType.IN, StockMovement.MovementType.OUT}:
        movements = movements.filter(movement_type=movement_type)
    return movements[:limit]


def get_filtered_movements(
    *,
    period: str = "today",
    month_str: str = "",
    year_str: str = "",
    movement_type: str = "",
):
    qs = StockMovement.objects.select_related("part", "part__category").all()
    now = timezone.localtime(timezone.now())
    today = now.date()

    if movement_type in {StockMovement.MovementType.IN, StockMovement.MovementType.OUT}:
        qs = qs.filter(movement_type=movement_type)

    # Si el dueño escoge un mes puntual (ej. "2026-12"), tiene prioridad
    if month_str:
        try:
            parsed = datetime.strptime(month_str.strip(), "%Y-%m")
            qs = qs.filter(created_at__year=parsed.year, created_at__month=parsed.month)
            return qs
        except ValueError:
            pass

    # Si escoge un año puntual (ej. "2026")
    if year_str.strip().isdigit():
        qs = qs.filter(created_at__year=int(year_str.strip()))
        return qs

    if period == "today":
        qs = qs.filter(created_at__date=today)
    elif period == "week":
        start_of_week = today - timedelta(days=today.weekday())
        qs = qs.filter(created_at__date__gte=start_of_week, created_at__date__lte=today)
    elif period == "month":
        qs = qs.filter(created_at__year=today.year, created_at__month=today.month)
    elif period == "year":
        qs = qs.filter(created_at__year=today.year)
    # "all" devuelve el histórico completo

    return qs


def get_movements_summary(movements_queryset):
    line_total_expr = ExpressionWrapper(F("quantity") * F("unit_price"), output_field=MONEY_FIELD)
    profit_expr = ExpressionWrapper(
        (F("unit_price") - F("unit_cost")) * F("quantity"),
        output_field=MONEY_FIELD,
    )

    return movements_queryset.aggregate(
        total_operations=Count("id"),
        total_sales=Coalesce(
            Sum(line_total_expr, filter=Q(movement_type=StockMovement.MovementType.OUT)),
            Value(Decimal("0.00"), output_field=MONEY_FIELD),
        ),
        total_purchases=Coalesce(
            Sum(line_total_expr, filter=Q(movement_type=StockMovement.MovementType.IN)),
            Value(Decimal("0.00"), output_field=MONEY_FIELD),
        ),
        total_profit=Coalesce(
            Sum(profit_expr, filter=Q(movement_type=StockMovement.MovementType.OUT)),
            Value(Decimal("0.00"), output_field=MONEY_FIELD),
        ),
    )


def get_monthly_breakdown(limit: int = 12):
    line_total_expr = ExpressionWrapper(F("quantity") * F("unit_price"), output_field=MONEY_FIELD)
    profit_expr = ExpressionWrapper(
        (F("unit_price") - F("unit_cost")) * F("quantity"),
        output_field=MONEY_FIELD,
    )

    return (
        StockMovement.objects.annotate(month=TruncMonth("created_at"))
        .values("month")
        .annotate(
            sales=Coalesce(
                Sum(line_total_expr, filter=Q(movement_type=StockMovement.MovementType.OUT)),
                Value(Decimal("0.00"), output_field=MONEY_FIELD),
            ),
            purchases=Coalesce(
                Sum(line_total_expr, filter=Q(movement_type=StockMovement.MovementType.IN)),
                Value(Decimal("0.00"), output_field=MONEY_FIELD),
            ),
            profit=Coalesce(
                Sum(profit_expr, filter=Q(movement_type=StockMovement.MovementType.OUT)),
                Value(Decimal("0.00"), output_field=MONEY_FIELD),
            ),
            operations=Count("id"),
        )
        .order_by("-month")[:limit]
    )


def get_yearly_breakdown():
    line_total_expr = ExpressionWrapper(F("quantity") * F("unit_price"), output_field=MONEY_FIELD)
    profit_expr = ExpressionWrapper(
        (F("unit_price") - F("unit_cost")) * F("quantity"),
        output_field=MONEY_FIELD,
    )

    return (
        StockMovement.objects.annotate(year=TruncYear("created_at"))
        .values("year")
        .annotate(
            sales=Coalesce(
                Sum(line_total_expr, filter=Q(movement_type=StockMovement.MovementType.OUT)),
                Value(Decimal("0.00"), output_field=MONEY_FIELD),
            ),
            purchases=Coalesce(
                Sum(line_total_expr, filter=Q(movement_type=StockMovement.MovementType.IN)),
                Value(Decimal("0.00"), output_field=MONEY_FIELD),
            ),
            profit=Coalesce(
                Sum(profit_expr, filter=Q(movement_type=StockMovement.MovementType.OUT)),
                Value(Decimal("0.00"), output_field=MONEY_FIELD),
            ),
            operations=Count("id"),
        )
        .order_by("-year")
    )