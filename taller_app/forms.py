from django import forms
from .models import Category, Part, StockMovement

INPUT_CLASS = "w-full rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name"]
        widgets = {
            "name": forms.TextInput(
                attrs={
                    "class": INPUT_CLASS,
                    "placeholder": "Ej. Filtros, Aceites, Suspensión...",
                }
            ),
        }


class PartForm(forms.ModelForm):
    class Meta:
        model = Part
        fields = ["category", "sku", "name", "cost_price", "price", "stock", "min_stock"]
        labels = {
            "category": "Categoría",
            "sku": "Código / SKU",
            "name": "Nombre del repuesto",
            "cost_price": "Costo de compra unitario",
            "price": "Precio de venta unitario",
            "stock": "Stock actual",
            "min_stock": "Stock mínimo de alerta",
        }
        widgets = {
            "category": forms.Select(attrs={"class": INPUT_CLASS}),
            "sku": forms.TextInput(attrs={"class": INPUT_CLASS, "placeholder": "Ej. FRN-003"}),
            "name": forms.TextInput(attrs={"class": INPUT_CLASS, "placeholder": "Nombre del repuesto"}),
            "cost_price": forms.NumberInput(attrs={"class": INPUT_CLASS, "step": "0.01", "min": "0"}),
            "price": forms.NumberInput(attrs={"class": INPUT_CLASS, "step": "0.01", "min": "0.01"}),
            "stock": forms.NumberInput(attrs={"class": INPUT_CLASS, "min": "0"}),
            "min_stock": forms.NumberInput(attrs={"class": INPUT_CLASS, "min": "0"}),
        }

    def clean_price(self):
        price = self.cleaned_data["price"]
        if price <= 0:
            raise forms.ValidationError("El precio de venta debe ser mayor que 0.")
        return price


class StockMovementForm(forms.Form):
    movement_type = forms.ChoiceField(
        label="Tipo de movimiento",
        choices=StockMovement.MovementType.choices,
        widget=forms.Select(attrs={"class": INPUT_CLASS}),
    )
    quantity = forms.IntegerField(
        label="Cantidad",
        min_value=1,
        widget=forms.NumberInput(attrs={"class": INPUT_CLASS, "min": "1", "placeholder": "Ej. 5"}),
    )
    unit_price = forms.DecimalField(
        label="Valor unitario (opcional)",
        required=False,
        min_value=0,
        decimal_places=2,
        max_digits=10,
        widget=forms.NumberInput(
            attrs={
                "class": INPUT_CLASS,
                "step": "0.01",
                "placeholder": "Vacío = precio/costo actual",
            }
        ),
    )
    update_part_cost = forms.BooleanField(
        label="Actualizar costo base del repuesto si es compra",
        required=False,
        initial=True,
    )
    note = forms.CharField(
        label="Detalle / Motivo",
        required=False,
        max_length=255,
        widget=forms.TextInput(
            attrs={
                "class": INPUT_CLASS,
                "placeholder": "Ej. Factura proveedor o cliente",
            }
        ),
    )


class StockMovementEditForm(forms.Form):
    unit_price = forms.DecimalField(
        label="Valor unitario corregido",
        min_value=0,
        decimal_places=2,
        max_digits=10,
        widget=forms.NumberInput(attrs={"class": INPUT_CLASS, "step": "0.01"}),
    )
    update_part_cost = forms.BooleanField(
        label="Actualizar también el costo actual del repuesto (solo aplica a compras)",
        required=False,
        initial=False,
    )
    note = forms.CharField(
        label="Detalle / Motivo",
        required=False,
        max_length=255,
        widget=forms.TextInput(attrs={"class": INPUT_CLASS}),
    )