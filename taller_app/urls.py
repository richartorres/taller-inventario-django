from django.urls import path
from . import views

app_name = "taller_app"

urlpatterns = [
    path("", views.part_list, name="part_list"),
    path("nuevo/", views.part_create, name="part_create"),
    path("categorias/", views.category_list_create, name="category_list_create"),
    path("movimientos/", views.movement_report, name="movement_report"),
    path("movimientos/<int:pk>/editar/", views.movement_update, name="movement_update"),
    path("<int:pk>/", views.part_detail, name="part_detail"),
    path("<int:pk>/editar/", views.part_update, name="part_update"),
    path("<int:pk>/eliminar/", views.part_delete, name="part_delete"),
    path("<int:pk>/movimiento/", views.part_movement, name="part_movement"),
    path("movimientos/exportar-csv/", views.movement_export_csv, name="movement_export_csv"),
]