from django.shortcuts import render, redirect
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.contrib.messages import get_messages
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from .forms import UserRegistrationForm, UserLoginForm, UserProfileUpdateForm
from .models import CustomUser, UserProfile


def get_role_dashboard_url(user):
    """
    Directs authenticated users to their designated role dashboard or overview.
    """
    if user.is_superuser or user.role == CustomUser.Role.ADMIN:
        return reverse('challenges:admin_review_list')
    return reverse('dashboard:home')


def register_view(request):
    if request.user.is_authenticated:
        return redirect(get_role_dashboard_url(request.user))

    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(
                request,
                f"Welcome to SocioSolve, {user.full_name}! Your account as '{user.get_role_display()}' has been established."
            )
            return redirect(get_role_dashboard_url(user))
        else:
            messages.error(request, "Please correct the errors in the registration form.")
    else:
        form = UserRegistrationForm()

    return render(request, 'accounts/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect(get_role_dashboard_url(request.user))

    redirect_to = request.GET.get('next')

    if request.method == 'POST':
        form = UserLoginForm(request.POST)
        if form.is_valid():
            user = form.user
            selected_uni = form.cleaned_data.get('university')
            if selected_uni and user.role in [CustomUser.Role.FACULTY, CustomUser.Role.STUDENT]:
                user.university = selected_uni
                user.organization_name = selected_uni.name
                user.save(update_fields=['university', 'organization_name', 'updated_at'])
            login(request, user)
            messages.success(request, f"Welcome back, {user.full_name}.")
            # Security: Sanitize redirect_to against Open Redirect attacks
            if redirect_to and url_has_allowed_host_and_scheme(url=redirect_to, allowed_hosts={request.get_host()}):
                return redirect(redirect_to)
            return redirect(get_role_dashboard_url(user))
        else:
            messages.error(request, "Invalid authentication credentials.")
    else:
        form = UserLoginForm()

    return render(request, 'accounts/login.html', {'form': form, 'next': redirect_to})


def logout_view(request):
    # Consume and flush any leftover authenticated session messages so they do not leak
    storage = get_messages(request)
    for _ in storage:
        pass
    logout(request)
    messages.info(request, "You have been securely logged out of SocioSolve.")
    return redirect('accounts:login')


@login_required
def profile_view(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)

    if request.method == 'POST':
        form = UserProfileUpdateForm(request.POST, instance=profile)
        if form.is_valid():
            user = request.user
            user.full_name = form.cleaned_data['full_name']
            user.phone_number = form.cleaned_data.get('phone_number')
            user.organization_name = form.cleaned_data.get('organization_name')
            user.bio = form.cleaned_data.get('bio')
            user.save(update_fields=['full_name', 'phone_number', 'organization_name', 'bio', 'updated_at'])

            form.save()
            messages.success(request, "Your profile and institutional credentials have been updated.")
            return redirect('accounts:profile')
        else:
            messages.error(request, "Please review the errors in the profile form.")
    else:
        initial_data = {
            'full_name': request.user.full_name,
            'phone_number': request.user.phone_number,
            'organization_name': request.user.organization_name,
            'bio': request.user.bio,
        }
        form = UserProfileUpdateForm(instance=profile, initial=initial_data)

    return render(request, 'accounts/profile.html', {
        'form': form,
        'profile': profile,
        'user': request.user,
    })
