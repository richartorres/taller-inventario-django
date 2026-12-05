from django.contrib import admin
from .models import Category, Part

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("id","name")
    search_fields = ("name",)

@admin.register(Part)
class PartAdmin(admin.ModelAdmin):
    list_display = ("sku","name","category","price","stock")
    list_filter = ("category",)
    search_fields = ("name","sku")


