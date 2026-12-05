from .permissions import is_owner


def user_role_context(request):
    return {
        "is_owner": is_owner(request.user),
    }