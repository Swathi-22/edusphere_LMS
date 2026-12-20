from functools import wraps
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.shortcuts import redirect

def role_required(role):
    def decorator(view_func):
        @wraps(view_func)
        @login_required(login_url='login')
        def wrapper(request, *args, **kwargs):
            if request.user.role != role or not request.user.is_active:
                messages.error(request, 'You are not authorized to access this page.')
                return redirect('login')
            if role == 'INSTRUCTOR' and not request.user.is_approved:
                messages.warning(request, 'Your instructor account is awaiting administrator approval.')
                return redirect('login')
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator

instructor_required = role_required('INSTRUCTOR')
student_required = role_required('STUDENT')
