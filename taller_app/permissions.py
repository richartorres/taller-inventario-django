from functools import wraps
from django.contrib import messages
from django.shortcuts import redirect


def is_owner(user):
    """Retorna True si el usuario es superusuario o pertenece al grupo 'Administrador'."""
    if not user or not user.is_authenticated:
        return False
    return user.is_superuser or user.groups.filter(name="Administrador").exists()


def owner_required(view_func):
    """Restringe el acceso a vistas administrativas/financieras solo al dueño."""
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not is_owner(request.user):
            messages.error(
                request,
                "Solo el administrador puede acceder a esta sección.",
            )
            return redirect("taller_app:part_list")
        return view_func(request, *args, **kwargs)

    return _wrapped_view