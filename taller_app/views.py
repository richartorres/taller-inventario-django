import csv
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import (
    CategoryForm,
    PartForm,
    StockMovementEditForm,
    StockMovementForm,
)
from .models import Part, StockMovement
from .permissions import owner_required
from .selectors import (
    get_categories_with_counts,
    get_filtered_movements,
    get_filtered_parts,
    get_inventory_summary,
    get_monthly_breakdown,
    get_movements_summary,
    get_part_movements,
    get_yearly_breakdown,
)
from .services import register_stock_movement, update_stock_movement_pricing


@login_required
def part_list(request):
    query = request.GET.get("q", "").strip()
    category_id = request.GET.get("category", "").strip()
    low_stock_only = request.GET.get("low_stock") == "1"

    parts = get_filtered_parts(
        query=query,
        category_id=category_id,
        low_stock_only=low_stock_only,
    )
    summary = get_inventory_summary(parts)
    categories = get_categories_with_counts()

    context = {
        "parts": parts,
        "categories": categories,
        "summary": summary,
        "query": query,
        "selected_category": category_id,
        "low_stock_only": low_stock_only,
    }
    return render(request, "taller_app/part_list.html", context)


@login_required
def part_detail(request, pk):
    part = get_object_or_404(Part.objects.select_related("category"), pk=pk)
    movement_filter = request.GET.get("type", "").strip()
    movements = get_part_movements(part=part, movement_type=movement_filter, limit=25)
    movement_form = StockMovementForm()

    return render(
        request,
        "taller_app/part_detail.html",
        {
            "part": part,
            "movements": movements,
            "movement_form": movement_form,
            "movement_filter": movement_filter,
            "movement_choices": StockMovement.MovementType.choices,
        },
    )


@login_required
def part_movement(request, pk):
    part = get_object_or_404(Part, pk=pk)

    if request.method == "POST":
        form = StockMovementForm(request.POST)
        if form.is_valid():
            try:
                movement = register_stock_movement(
                    part=part,
                    movement_type=form.cleaned_data["movement_type"],
                    quantity=form.cleaned_data["quantity"],
                    unit_price=form.cleaned_data["unit_price"],
                    update_part_cost=form.cleaned_data["update_part_cost"],
                    note=form.cleaned_data["note"],
                )
                messages.success(
                    request,
                    f"Movimiento registrado: {movement.get_movement_type_display()} de {movement.quantity} und. (${movement.total_value}).",
                )
            except ValidationError as exc:
                messages.error(request, exc.message)
        else:
            messages.error(request, "Revisa los datos ingresados en el movimiento.")

    return redirect("taller_app:part_detail", pk=part.pk)


@login_required
@owner_required
def movement_report(request):
    period = request.GET.get("period", "today").strip()
    month_str = request.GET.get("month", "").strip()
    year_str = request.GET.get("year", "").strip()
    movement_type = request.GET.get("type", "").strip()

    movements = get_filtered_movements(
        period=period,
        month_str=month_str,
        year_str=year_str,
        movement_type=movement_type,
    )
    summary = get_movements_summary(movements)
    monthly_breakdown = get_monthly_breakdown(limit=12)
    yearly_breakdown = get_yearly_breakdown()

    return render(
        request,
        "taller_app/movement_report.html",
        {
            "movements": movements[:100],
            "summary": summary,
            "monthly_breakdown": monthly_breakdown,
            "yearly_breakdown": yearly_breakdown,
            "period": period,
            "month_str": month_str,
            "year_str": year_str,
            "movement_type": movement_type,
            "movement_choices": StockMovement.MovementType.choices,
        },
    )


@login_required
@owner_required
def movement_update(request, pk):
    movement = get_object_or_404(StockMovement.objects.select_related("part"), pk=pk)

    if request.method == "POST":
        form = StockMovementEditForm(request.POST)
        if form.is_valid():
            try:
                update_stock_movement_pricing(
                    movement=movement,
                    unit_price=form.cleaned_data["unit_price"],
                    update_part_cost=form.cleaned_data["update_part_cost"],
                    note=form.cleaned_data["note"],
                )
                messages.success(request, "Precio/detalle del movimiento actualizado correctamente.")
                return redirect("taller_app:part_detail", pk=movement.part.pk)
            except ValidationError as exc:
                messages.error(request, exc.message)
    else:
        form = StockMovementEditForm(
            initial={
                "unit_price": movement.unit_price,
                "note": movement.note,
            }
        )

    return render(
        request,
        "taller_app/movement_form.html",
        {
            "form": form,
            "movement": movement,
        },
    )


@login_required
def part_create(request):
    if request.method == "POST":
        form = PartForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Repuesto registrado correctamente en el inventario.")
            return redirect("taller_app:part_list")
    else:
        form = PartForm()

    return render(
        request,
        "taller_app/part_form.html",
        {
            "form": form,
            "page_title": "Registrar repuesto",
            "submit_label": "Guardar repuesto",
        },
    )


@login_required
@owner_required
def part_update(request, pk):
    part = get_object_or_404(Part, pk=pk)

    if request.method == "POST":
        form = PartForm(request.POST, instance=part)
        if form.is_valid():
            form.save()
            messages.success(request, "Datos del repuesto actualizados.")
            return redirect("taller_app:part_detail", pk=part.pk)
    else:
        form = PartForm(instance=part)

    return render(
        request,
        "taller_app/part_form.html",
        {
            "form": form,
            "part": part,
            "page_title": f"Editar: {part.name}",
            "submit_label": "Actualizar repuesto",
        },
    )


@login_required
@owner_required
def part_delete(request, pk):
    part = get_object_or_404(Part, pk=pk)

    if request.method == "POST":
        part.delete()
        messages.success(request, "Repuesto eliminado del inventario.")
        return redirect("taller_app:part_list")

    return render(request, "taller_app/part_confirm_delete.html", {"part": part})


@login_required
def category_list_create(request):
    if request.method == "POST":
        form = CategoryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Categoría creada correctamente.")
            return redirect("taller_app:category_list_create")
    else:
        form = CategoryForm()

    categories = get_categories_with_counts()
    return render(
        request,
        "taller_app/category_list.html",
        {
            "form": form,
            "categories": categories,
        },
    )


@login_required
@owner_required
def movement_export_csv(request):
    period = request.GET.get("period", "today").strip()
    month_str = request.GET.get("month", "").strip()
    year_str = request.GET.get("year", "").strip()
    movement_type = request.GET.get("type", "").strip()

    movements = get_filtered_movements(
        period=period,
        month_str=month_str,
        year_str=year_str,
        movement_type=movement_type,
    )

    stamp = timezone.localtime(timezone.now()).strftime("%Y%m%d_%H%M")
    filename = f"reporte_movimientos_{period or 'filtro'}_{stamp}.csv"

    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    # BOM para que Excel en español reconozca tildes y caracteres especiales sin dañarse
    response.write("\ufeff")

    writer = csv.writer(response)
    writer.writerow([
        "Fecha",
        "SKU",
        "Repuesto",
        "Tipo",
        "Cantidad",
        "Valor unitario",
        "Total",
        "Ganancia estimada",
        "Detalle",
    ])

    for mov in movements:
        local_dt = timezone.localtime(mov.created_at).strftime("%Y-%m-%d %H:%M")
        profit_val = mov.estimated_profit if mov.movement_type == StockMovement.MovementType.OUT else ""
        writer.writerow([
            local_dt,
            mov.part.sku,
            mov.part.name,
            mov.get_movement_type_display(),
            mov.quantity,
            mov.unit_price,
            mov.total_value,
            profit_val,
            mov.note,
        ])

    return response