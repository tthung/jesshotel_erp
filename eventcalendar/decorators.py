from django.http import HttpResponseForbidden
from functools import wraps

def role_or_role_required(allowed_roles=None, allow_superuser=True, allow_manager=True):
    allowed_roles = allowed_roles or []

    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            user = request.user
            if not user.is_authenticated:
                return HttpResponseForbidden("You need to log in.")
            if allow_superuser and user.is_superuser:
                return view_func(request, *args, **kwargs)
            if allow_manager and getattr(user, 'is_manager', False):
                return view_func(request, *args, **kwargs)

            # Kiểm tra role
            user_roles = (
                user.employee.roles.values_list('name', flat=True)
                if hasattr(user, 'employee') else []
            )
            if any(role in allowed_roles for role in user_roles):
                return view_func(request, *args, **kwargs)

            return HttpResponseForbidden("You do not have permission.")
        return _wrapped_view
    return decorator