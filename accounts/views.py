from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from .email_service import RegistrationEmailError, send_registration_email
from .models import User


def register_view(request):
    if request.user.is_authenticated:
        return redirect(role_redirect(request.user))

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')
        role = request.POST.get('role', 'STUDENT')

        if role not in ['STUDENT', 'INSTRUCTOR']:
            messages.error(request, 'Invalid account type.')

        elif not username or not email or not password:
            messages.error(request, 'Please fill in all required fields.')

        elif password != confirm_password:
            messages.error(request, 'Passwords do not match.')

        elif User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists.')

        elif User.objects.filter(email=email).exists():
            messages.error(request, 'Email already exists.')

        else:
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
                role=role,
                is_active=True,
                is_approved=(role == 'STUDENT')
            )

            email_sent = True
            try:
                send_registration_email(user)
            except RegistrationEmailError as exc:
                email_sent = False
                messages.warning(request, str(exc))

            if role == 'INSTRUCTOR':
                email_message = (
                    'Check your email and wait for admin approval.'
                    if email_sent else
                    'Wait for admin approval. The confirmation email could not be sent.'
                )
                messages.success(
                    request,
                    f'Registration successful. {email_message}'
                )
                return redirect('login')

            email_message = (
                'Check your email, then login.'
                if email_sent else
                'You can login now, but the confirmation email could not be sent.'
            )
            messages.success(
                request,
                f'Student account created successfully. {email_message}'
            )
            return redirect('login') 
    return render(request, 'accounts/register.html')


def role_redirect(user):
    if user.is_admin_user:
        return 'dashboard'
    if user.role == user.Role.INSTRUCTOR:
        return 'instructor_dashboard'
    return 'student_dashboard'


def login_view(request):
    if request.user.is_authenticated:
        return redirect(role_redirect(request.user))
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        if not username or not password:
            messages.error(request, 'Please enter username and password.')
        else:
            user = authenticate(request, username=username, password=password)
            if user is None:
                messages.error(request, 'Invalid username or password.')
            elif not user.is_active:
                messages.error(request, 'Your account is inactive. Contact administrator.')
            elif user.role == user.Role.INSTRUCTOR and not user.is_approved:
                messages.warning(request, 'Your instructor account is waiting for administrator approval.')
            else:
                login(request, user)
                messages.success(request, f'Welcome to EduSphere, {user.get_full_name() or user.username}.')
                return redirect(role_redirect(user))
    return render(request, 'accounts/login.html')


@login_required(login_url='login')
@require_POST
def logout_view(request):
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('login')
