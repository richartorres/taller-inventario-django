from decimal import Decimal
from django.db import models

class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
            return self.name


class Part(models.Model):
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="parts")

    name = models.CharField(max_length=150)
    sku = models.CharField(max_length=40, unique=True)
    cost_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.PositiveIntegerField(default=0)
    min_stock = models.PositiveIntegerField(default=3)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
            return f"{self.sku} - {self.name}"
    
    @property
    def is_low_stock(self) -> bool:
        return self.stock <= self.min_stock
    @property
    def unit_profit(self) -> Decimal:
        return self.price - self.cost_price

class StockMovement(models.Model):
    class MovementType(models.TextChoices):
        IN = "IN", "Compra"
        OUT = "OUT", "Venta"

    part = models.ForeignKey(
        Part,
        on_delete=models.PROTECT,
        related_name="movements",
    )
    movement_type = models.CharField(max_length=3, choices=MovementType.choices)
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    unit_cost = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    note = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.get_movement_type_display()} ({self.quantity}) - {self.part.sku}"
    
    @property
    def total_value(self) -> Decimal:
        return self.quantity * self.unit_price

    @property
    def estimated_profit(self) -> Decimal:
        if self.movement_type == self.MovementType.OUT:
            return (self.unit_price - self.unit_cost) * self.quantity
        return Decimal("0.00")
        