from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.core.exceptions import PermissionDenied
from django.contrib import messages
from django.db import transaction
from django.db.models import Q

from .models import IndustryProfile, PartnershipRequest, Sponsorship
from .forms import IndustryProfileForm, PartnershipRequestForm
from accounts.models import CustomUser
from accounts.decorators import role_required


def partner_directory_view(request):
    """Public directory of verified Industry Partners."""
    queryset = IndustryProfile.objects.filter(
        verification_status=IndustryProfile.VerificationStatus.VERIFIED
    ).order_by('company_name')

    query = request.GET.get('q', '').strip()
    if query:
        queryset = queryset.filter(
            Q(company_name__icontains=query) |
            Q(industry_sector__icontains=query) |
            Q(location__icontains=query) |
            Q(expertise__icontains=query)
        )

    context = {
        'partners': queryset,
        'query': query,
        'total_partners': queryset.count(),
    }
    return render(request, 'partnerships/partner_directory.html', context)


@login_required
def industry_dashboard_view(request):
    """Portal for authenticated Industry Partners to manage their profile, sponsorships, and proposals."""
    if request.user.role not in [CustomUser.Role.INDUSTRY, CustomUser.Role.ADMIN]:
        messages.warning(request, "Access restricted to Industry Partners and Administrators.")
        return redirect('dashboard:home')

    profile = IndustryProfile.objects.filter(user=request.user).first()
    if not profile:
        return redirect('partnerships:profile_setup')

    requests_qs = profile.partnership_requests.select_related('project', 'challenge').order_by('-created_at')
    sponsorships = profile.sponsorships.select_related('project').order_by('-created_at')

    context = {
        'profile': profile,
        'partnership_requests': requests_qs,
        'sponsorships': sponsorships,
    }
    return render(request, 'partnerships/industry_dashboard.html', context)


@login_required
def industry_profile_setup_view(request):
    """Create or edit the authenticated user's IndustryProfile."""
    if request.user.role not in [CustomUser.Role.INDUSTRY, CustomUser.Role.ADMIN]:
        raise PermissionDenied("Only Industry Partner accounts can manage an Industry Profile.")

    profile = IndustryProfile.objects.filter(user=request.user).first()
    if request.method == 'POST':
        form = IndustryProfileForm(request.POST, instance=profile)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.user = request.user
            obj.save()
            messages.success(request, f"Industry profile '{obj.company_name}' saved.")
            return redirect('partnerships:dashboard')
    else:
        form = IndustryProfileForm(instance=profile)

    return render(request, 'partnerships/industry_profile_form.html', {'form': form, 'profile': profile})


@login_required
def partnership_request_create_view(request):
    """Submit a mentorship, resource, or sponsorship proposal for a Project or Challenge."""
    if request.user.role not in [CustomUser.Role.INDUSTRY, CustomUser.Role.ADMIN]:
        raise PermissionDenied("Only Industry Partners can submit partnership proposals.")

    profile = IndustryProfile.objects.filter(user=request.user).first()
    if not profile:
        messages.info(request, "Please create your Industry Profile first.")
        return redirect('partnerships:profile_setup')

    if request.method == 'POST':
        form = PartnershipRequestForm(request.POST)
        if form.is_valid():
            req_obj = form.save(commit=False)
            req_obj.industry = profile
            req_obj.save()
            messages.success(request, "Partnership proposal submitted for review.")
            return redirect('partnerships:dashboard')
    else:
        form = PartnershipRequestForm()

    return render(request, 'partnerships/partnership_request_form.html', {'form': form, 'profile': profile})


@role_required([CustomUser.Role.ADMIN])
def admin_partner_queue_view(request):
    """Admin moderation queue for Industry Profile verifications and Partnership Requests."""
    pending_profiles = IndustryProfile.objects.filter(
        verification_status=IndustryProfile.VerificationStatus.PENDING
    ).order_by('-created_at')
    pending_requests = PartnershipRequest.objects.filter(
        status=PartnershipRequest.Status.PENDING
    ).select_related('industry', 'project', 'challenge').order_by('-created_at')

    context = {
        'pending_profiles': pending_profiles,
        'pending_requests': pending_requests,
    }
    return render(request, 'partnerships/admin_partner_queue.html', context)


@role_required([CustomUser.Role.ADMIN])
@require_POST
def admin_verify_industry_view(request, pk):
    profile = get_object_or_404(IndustryProfile, pk=pk)
    action = request.POST.get('action')
    if action == 'VERIFIED':
        profile.verification_status = IndustryProfile.VerificationStatus.VERIFIED
        messages.success(request, f"Industry partner '{profile.company_name}' verified.")
    elif action == 'REJECTED':
        profile.verification_status = IndustryProfile.VerificationStatus.REJECTED
        messages.warning(request, f"Industry partner '{profile.company_name}' rejected.")
    profile.save(update_fields=['verification_status', 'updated_at'])
    return redirect('partnerships:admin_queue')


@role_required([CustomUser.Role.ADMIN])
@require_POST
def admin_review_partnership_view(request, pk):
    req_obj = get_object_or_404(PartnershipRequest.objects.select_related('industry', 'project'), pk=pk)
    action = request.POST.get('action')
    with transaction.atomic():
        if action == 'ACCEPTED':
            req_obj.status = PartnershipRequest.Status.ACCEPTED
            req_obj.reviewed_by = request.user
            req_obj.save(update_fields=['status', 'reviewed_by', 'updated_at'])
            if req_obj.project:
                Sponsorship.objects.get_or_create(
                    industry=req_obj.industry,
                    project=req_obj.project,
                    partnership_request=req_obj,
                    defaults={
                        'title': f"{req_obj.get_partnership_type_display()} — {req_obj.industry.company_name}",
                        'contribution_details': req_obj.proposed_contribution,
                        'status': Sponsorship.Status.COMMITTED,
                    }
                )
            messages.success(request, f"Partnership request from '{req_obj.industry.company_name}' accepted.")
        elif action == 'REJECTED':
            req_obj.status = PartnershipRequest.Status.REJECTED
            req_obj.reviewed_by = request.user
            req_obj.save(update_fields=['status', 'reviewed_by', 'updated_at'])
            messages.warning(request, f"Partnership request from '{req_obj.industry.company_name}' declined.")
    return redirect('partnerships:admin_queue')
