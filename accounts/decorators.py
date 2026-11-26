from functools import wraps
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect
from django.contrib import messages


def role_required(allowed_roles):
    """
    Decorator to restrict view access to specific CustomUser roles.
    Allowed roles can be passed as a list of role strings, e.g. ['CITIZEN', 'NGO'].
    Staff/Superusers are always permitted.
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                if hasattr(request, '_messages'):
                    messages.warning(request, "Please log in to access this area.")
                return redirect('accounts:login')
            if request.user.is_superuser or request.user.is_staff or request.user.role in allowed_roles:
                return view_func(request, *args, **kwargs)
            if hasattr(request, '_messages'):
                messages.error(request, "You do not possess the required institutional role to view this section.")
            raise PermissionDenied("Access restricted to authorized roles.")
        return _wrapped_view
    return decorator
