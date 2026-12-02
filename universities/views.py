import os
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.core.exceptions import PermissionDenied, ValidationError
from django.contrib import messages
from django.db.models import Q, Count
from django.db import transaction
from django.urls import reverse

from .models import UniversityProfile, Department, UniversityExpertise
from .forms import (
    UniversityProfileForm, DepartmentForm, UniversityExpertiseForm,
    ChallengeAdoptionRequestForm, AdoptionReviewForm, UniversityVerificationForm
)
from .services.matching import calculate_match_score, find_matching_challenges, find_matching_universities
from challenges.models import Challenge, ChallengeAdoptionRequest, Category
from accounts.models import CustomUser
from accounts.decorators import role_required
from accounts.permissions import can_manage_university, can_verify_university, can_adopt_challenges


# ==============================================================================
# 1. PUBLIC DIRECTORY & PROFILES
# ==============================================================================

def university_directory_view(request):
    """
    Public directory of academic institutions.
    Strictly displays only VERIFIED accredited institutions.
    Provides keyword search, location filter, and pagination.
    Excludes sensitive administrative and internal user contact details.
    """
    queryset = UniversityProfile.objects.filter(
        verification_status=UniversityProfile.VerificationStatus.VERIFIED
    ).annotate(
        dept_count=Count('departments', distinct=True),
        exp_count=Count('expertise_areas', distinct=True)
    ).order_by('name')

    query = request.GET.get('q', '').strip()
    if query:
        queryset = queryset.filter(
            Q(name__icontains=query) |
            Q(code__icontains=query) |
            Q(location__icontains=query) |
            Q(description__icontains=query)
        )

    location = request.GET.get('location', '').strip()
    if location:
        queryset = queryset.filter(location__icontains=location)

    paginator = Paginator(queryset, 9)
    page_obj = paginator.get_page(request.GET.get('page'))

    context = {
        'page_obj': page_obj,
        'universities': page_obj.object_list,
        'query': query,
        'selected_location': location,
        'total_count': paginator.count,
    }
    return render(request, 'universities/university_directory.html', context)


def university_detail_view(request, slug):
    """
    Public profile station for an academic institution.
    Enforces privacy: unverified (PENDING or REJECTED) institutions can only be viewed
    by their designated administrator or a platform administrator.
    """
    university = get_object_or_404(
        UniversityProfile.objects.prefetch_related('departments', 'expertise_areas'),
        slug=slug
    )

    can_edit = can_manage_university(request.user, university)
    is_admin = request.user.is_authenticated and (request.user.is_staff or request.user.role == CustomUser.Role.ADMIN)

    if university.verification_status != UniversityProfile.VerificationStatus.VERIFIED:
        if not (can_edit or is_admin):
            raise PermissionDenied("This institution is currently undergoing accreditation review and is not publicly accessible.")

    # Active adopted challenges
    adopted_requests = ChallengeAdoptionRequest.objects.filter(
        university=university,
        status=ChallengeAdoptionRequest.Status.APPROVED
    ).select_related('challenge')

    context = {
        'university': university,
        'departments': university.departments.all(),
        'expertise_areas': university.expertise_areas.select_related('department').all(),
        'adopted_requests': adopted_requests,
        'can_edit': can_edit,
    }
    return render(request, 'universities/university_detail.html', context)


# ==============================================================================
# 2. UNIVERSITY PORTAL & DASHBOARD
# ==============================================================================

@login_required
def university_dashboard_view(request):
    """
    University portal dashboard for authenticated institutional administrators.
    Displays profile completion metrics, dynamic rule-based matching recommendations,
    and adoption pipeline statistics.
    """
    # Verify user role eligibility
    if request.user.role not in [CustomUser.Role.UNIVERSITY_ADMIN, CustomUser.Role.FACULTY, CustomUser.Role.ADMIN]:
        messages.warning(request, "Access restricted to academic faculty and university administrators.")
        return redirect('dashboard:home')

    university = UniversityProfile.objects.filter(user=request.user).first()
    if not university and request.user.role == CustomUser.Role.FACULTY and getattr(request.user, 'university_id', None):
        university = request.user.university
    if not university:
        # Prompt administrator to create their institutional profile
        messages.info(request, "Please establish your institutional profile to activate your university portal.")
        return redirect('universities:profile_create')

    departments = university.departments.all()
    expertise_areas = university.expertise_areas.all()

    # Calculate Profile Completion
    completion_score = 0
    total_checks = 8
    if university.name: completion_score += 1
    if university.code: completion_score += 1
    if university.description and len(university.description) > 20: completion_score += 1
    if university.location: completion_score += 1
    if university.website: completion_score += 1
    if university.contact_email: completion_score += 1
    if departments.count() > 0: completion_score += 1
    if expertise_areas.count() > 0: completion_score += 1
    profile_completion_pct = int((completion_score / total_checks) * 100)

    # Database-derived statistics
    adoption_requests = ChallengeAdoptionRequest.objects.filter(university=university).select_related('challenge')
    total_adoptions = adoption_requests.count()
    approved_adoptions = adoption_requests.filter(status=ChallengeAdoptionRequest.Status.APPROVED).count()
    pending_adoptions = adoption_requests.filter(status=ChallengeAdoptionRequest.Status.PENDING).count()

    # Available challenges open for adoption
    available_challenges_count = Challenge.objects.public_visible().filter(
        status__in=[Challenge.Status.OPEN_FOR_COLLABORATION, Challenge.Status.APPROVED]
    ).count()

    # Dynamic Rule-Based Challenge Recommendations (using matching engine)
    recommended_challenges = find_matching_challenges(university, limit=5)

    recent_activity = adoption_requests.order_by('-created_at')[:6]
    active_projects = university.projects.select_related('challenge', 'faculty_mentor').order_by('-created_at')

    context = {
        'university': university,
        'profile_completion_pct': profile_completion_pct,
        'total_departments': departments.count(),
        'total_expertise': expertise_areas.count(),
        'available_challenges_count': available_challenges_count,
        'total_adoptions': total_adoptions,
        'approved_adoptions': approved_adoptions,
        'pending_adoptions': pending_adoptions,
        'recommended_challenges': recommended_challenges,
        'recent_activity': recent_activity,
        'active_projects': active_projects,
    }
    return render(request, 'universities/university_dashboard.html', context)


@login_required
def university_profile_create_view(request):
    """Establishes a new UniversityProfile linked to the requesting administrator."""
    if request.user.role not in [CustomUser.Role.UNIVERSITY_ADMIN, CustomUser.Role.ADMIN]:
        raise PermissionDenied("Only designated university administrators can register an institution.")

    existing = UniversityProfile.objects.filter(user=request.user).first()
    if existing:
        return redirect('universities:profile_edit', slug=existing.slug)

    if request.method == 'POST':
        form = UniversityProfileForm(request.POST, request.FILES)
        if form.is_valid():
            uni = form.save(commit=False)
            uni.user = request.user
            uni.verification_status = UniversityProfile.VerificationStatus.PENDING
            uni.save()
            messages.success(request, f"Institutional profile for '{uni.name}' was successfully established.")
            return redirect('universities:dashboard')
    else:
        initial = {'contact_email': request.user.email}
        form = UniversityProfileForm(initial=initial)

    return render(request, 'universities/university_form.html', {
        'form': form,
        'action_title': 'Establish Institutional Profile'
    })


@login_required
def university_profile_edit_view(request, slug=None):
    """Allows university administrators to edit their own institutional details."""
    if slug:
        university = get_object_or_404(UniversityProfile, slug=slug)
    else:
        university = get_object_or_404(UniversityProfile, user=request.user)

    if not can_manage_university(request.user, university):
        raise PermissionDenied("You do not hold administrative privileges for this institution.")

    if request.method == 'POST':
        form = UniversityProfileForm(request.POST, request.FILES, instance=university)
        if form.is_valid():
            # Never allow modification of verification_status from client form
            form.save()
            messages.success(request, f"Profile for '{university.name}' was updated successfully.")
            return redirect('universities:detail', slug=university.slug)
    else:
        form = UniversityProfileForm(instance=university)

    return render(request, 'universities/university_form.html', {
        'form': form,
        'university': university,
        'action_title': f"Edit Profile — {university.name}"
    })


# ==============================================================================
# 3. DEPARTMENT MANAGEMENT (CRUD)
# ==============================================================================

@login_required
def department_list_create_view(request):
    """Lists and creates academic departments for the user's institution."""
    university = get_object_or_404(UniversityProfile, user=request.user)

    if request.method == 'POST':
        form = DepartmentForm(request.POST, university=university)
        if form.is_valid():
            dept = form.save(commit=False)
            dept.university = university
            dept.save()
            messages.success(request, f"Department '{dept.name}' successfully added.")
            return redirect('universities:departments')
    else:
        form = DepartmentForm(university=university)

    departments = university.departments.annotate(exp_count=Count('expertise_areas')).order_by('name')

    context = {
        'university': university,
        'departments': departments,
        'form': form,
    }
    return render(request, 'universities/department_list.html', context)


@login_required
def department_edit_view(request, pk):
    """Modifies an existing academic department."""
    dept = get_object_or_404(Department.objects.select_related('university'), pk=pk)
    if not can_manage_university(request.user, dept.university):
        raise PermissionDenied("Unauthorized modification of academic department.")

    if request.method == 'POST':
        form = DepartmentForm(request.POST, instance=dept, university=dept.university)
        if form.is_valid():
            form.save()
            messages.success(request, f"Department '{dept.name}' updated.")
            return redirect('universities:departments')
    else:
        form = DepartmentForm(instance=dept, university=dept.university)

    return render(request, 'universities/department_edit.html', {
        'form': form,
        'department': dept,
        'university': dept.university
    })


@login_required
def department_delete_view(request, pk):
    """Deletes an academic department if no critical dependencies block deletion."""
    dept = get_object_or_404(Department.objects.select_related('university'), pk=pk)
    if not can_manage_university(request.user, dept.university):
        raise PermissionDenied("Unauthorized deletion of academic department.")

    if request.method == 'POST':
        name = dept.name
        dept.delete()
        messages.info(request, f"Department '{name}' has been deleted.")
        return redirect('universities:departments')

    return render(request, 'universities/department_confirm_delete.html', {
        'department': dept,
        'university': dept.university
    })


# ==============================================================================
# 4. UNIVERSITY EXPERTISE MANAGEMENT (CRUD)
# ==============================================================================

@login_required
def expertise_list_create_view(request):
    """Lists and creates areas of expertise for the user's institution."""
    university = get_object_or_404(UniversityProfile, user=request.user)

    if request.method == 'POST':
        form = UniversityExpertiseForm(request.POST, university=university)
        if form.is_valid():
            exp = form.save(commit=False)
            exp.university = university
            exp.save()
            messages.success(request, f"Expertise domain '{exp.area_name}' registered.")
            return redirect('universities:expertise')
    else:
        form = UniversityExpertiseForm(university=university)

    expertise_list = university.expertise_areas.select_related('department').order_by('area_name')

    context = {
        'university': university,
        'expertise_list': expertise_list,
        'form': form,
    }
    return render(request, 'universities/expertise_list.html', context)


@login_required
def expertise_edit_view(request, pk):
    """Modifies an existing area of university expertise."""
    exp = get_object_or_404(UniversityExpertise.objects.select_related('university'), pk=pk)
    if not can_manage_university(request.user, exp.university):
        raise PermissionDenied("Unauthorized modification of expertise domain.")

    if request.method == 'POST':
        form = UniversityExpertiseForm(request.POST, instance=exp, university=exp.university)
        if form.is_valid():
            form.save()
            messages.success(request, f"Expertise '{exp.area_name}' updated.")
            return redirect('universities:expertise')
    else:
        form = UniversityExpertiseForm(instance=exp, university=exp.university)

    return render(request, 'universities/expertise_edit.html', {
        'form': form,
        'expertise': exp,
        'university': exp.university
    })


@login_required
def expertise_delete_view(request, pk):
    """Deletes an area of university expertise."""
    exp = get_object_or_404(UniversityExpertise.objects.select_related('university'), pk=pk)
    if not can_manage_university(request.user, exp.university):
        raise PermissionDenied("Unauthorized deletion of expertise domain.")

    if request.method == 'POST':
        name = exp.area_name
        exp.delete()
        messages.info(request, f"Expertise domain '{name}' removed.")
        return redirect('universities:expertise')

    return render(request, 'universities/expertise_confirm_delete.html', {
        'expertise': exp,
        'university': exp.university
    })


# ==============================================================================
# 5. UNIVERSITY CHALLENGE DISCOVERY & MATCHING
# ==============================================================================

@login_required
def university_challenge_discovery_view(request):
    """
    University-facing challenge discovery interface.
    Calculates dynamic alignment scores and explanations for the requesting institution.
    """
    user_uni = UniversityProfile.objects.filter(user=request.user).first()

    queryset = Challenge.objects.public_visible().select_related('category', 'submitter')

    # Keyword Search
    query = request.GET.get('q', '').strip()
    if query:
        queryset = queryset.filter(
            Q(title__icontains=query) |
            Q(description__icontains=query) |
            Q(location__icontains=query) |
            Q(required_skills__icontains=query)
        )

    # Category Filter
    category_slug = request.GET.get('category', '').strip()
    if category_slug:
        queryset = queryset.filter(category__slug=category_slug)

    # Priority Filter
    priority = request.GET.get('priority', '').strip()
    if priority in Challenge.Priority.values:
        queryset = queryset.filter(priority=priority)

    # Location Filter
    location = request.GET.get('location', '').strip()
    if location:
        queryset = queryset.filter(location__icontains=location)

    # Sorting
    sort = request.GET.get('sort', 'newest')
    if sort == 'oldest':
        queryset = queryset.order_by('created_at')
    else:
        queryset = queryset.order_by('-created_at')

    # Pre-fetch existing adoption requests by this university
    adopted_challenge_ids = set()
    if user_uni:
        adopted_challenge_ids = set(
            ChallengeAdoptionRequest.objects.filter(university=user_uni).values_list('challenge_id', flat=True)
        )

    # Calculate real-time match scores if university is authenticated
    challenges_with_match = []
    for ch in queryset:
        match_info = calculate_match_score(user_uni, ch) if user_uni else None
        is_adopted_by_us = ch.id in adopted_challenge_ids
        challenges_with_match.append({
            'challenge': ch,
            'match_info': match_info,
            'is_adopted_by_us': is_adopted_by_us,
            'is_eligible_for_adoption': ch.status in [Challenge.Status.OPEN_FOR_COLLABORATION, Challenge.Status.APPROVED] and not is_adopted_by_us
        })

    # If sorted by match score
    if sort == 'match' and user_uni:
        challenges_with_match.sort(key=lambda x: x['match_info']['total_score'] if x['match_info'] else 0, reverse=True)

    paginator = Paginator(challenges_with_match, 9)
    page_obj = paginator.get_page(request.GET.get('page'))

    categories = Category.objects.all().order_by('name')

    context = {
        'page_obj': page_obj,
        'items': page_obj.object_list,
        'university': user_uni,
        'categories': categories,
        'query': query,
        'selected_category': category_slug,
        'selected_priority': priority,
        'selected_location': location,
        'selected_sort': sort,
        'total_count': paginator.count,
    }
    return render(request, 'universities/challenge_discovery.html', context)


# ==============================================================================
# 6. CHALLENGE ADOPTION WORKFLOW
# ==============================================================================

@login_required
def challenge_adopt_view(request, slug):
    """
    Submits a formal challenge adoption request on behalf of a verified university.
    Enforces university verification, eligible challenge status, and duplicate prevention.
    """
    challenge = get_object_or_404(Challenge, slug=slug)

    # 1. Eligibility Check
    eligible_statuses = [Challenge.Status.APPROVED, Challenge.Status.OPEN_FOR_COLLABORATION]
    if challenge.status not in eligible_statuses:
        messages.error(request, f"This challenge is currently in '{challenge.get_status_display()}' status and is not open for adoption bids.")
        return redirect('challenges:detail', slug=challenge.slug)

    # 2. University Administrator Check
    university = UniversityProfile.objects.filter(user=request.user).first()
    if not university:
        messages.error(request, "You must represent an academic institution to adopt challenges.")
        return redirect('universities:profile_create')

    # 3. Verification Check
    if university.verification_status != UniversityProfile.VerificationStatus.VERIFIED:
        messages.error(request, "Accreditation pending: Only verified institutions are permitted to adopt societal challenges.")
        return redirect('universities:detail', slug=university.slug)

    # 4. Duplicate Check
    existing_request = ChallengeAdoptionRequest.objects.filter(challenge=challenge, university=university).first()
    if existing_request:
        messages.warning(request, f"Your institution has already submitted an adoption bid ({existing_request.get_status_display()}) for this challenge.")
        return redirect('challenges:detail', slug=challenge.slug)

    if request.method == 'POST':
        form = ChallengeAdoptionRequestForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                adoption = form.save(commit=False)
                adoption.challenge = challenge
                adoption.university = university
                adoption.submitted_by = request.user
                adoption.status = ChallengeAdoptionRequest.Status.PENDING
                adoption.save()

                messages.success(
                    request,
                    f"Adoption proposal for '{challenge.title}' submitted successfully! It has entered the administrative review pipeline."
                )
                return redirect('universities:dashboard')
    else:
        # Pre-fill proposed departments and expertise from university records
        default_depts = ", ".join([d.name for d in university.departments.all()[:2]])
        default_exp = ", ".join([e.area_name for e in university.expertise_areas.all()[:2]])
        initial = {
            'proposed_departments': default_depts,
            'relevant_expertise': default_exp,
            'estimated_duration_months': 6,
        }
        form = ChallengeAdoptionRequestForm(initial=initial)

    match_data = calculate_match_score(university, challenge)

    context = {
        'challenge': challenge,
        'university': university,
        'form': form,
        'match_data': match_data,
    }
    return render(request, 'universities/adoption_form.html', context)


# ==============================================================================
# 7. PLATFORM ADMINISTRATOR REVIEW (ADOPTIONS & VERIFICATIONS)
# ==============================================================================

@role_required([CustomUser.Role.ADMIN])
def admin_adoption_queue_view(request):
    """Platform administrator overview of all institutional adoption bids."""
    status_filter = request.GET.get('status', ChallengeAdoptionRequest.Status.PENDING)
    queryset = ChallengeAdoptionRequest.objects.select_related('challenge', 'university', 'submitted_by').order_by('-created_at')

    if status_filter:
        queryset = queryset.filter(status=status_filter)

    all_reqs = ChallengeAdoptionRequest.objects.all()
    stats = {
        'total': all_reqs.count(),
        'pending': all_reqs.filter(status=ChallengeAdoptionRequest.Status.PENDING).count(),
        'approved': all_reqs.filter(status=ChallengeAdoptionRequest.Status.APPROVED).count(),
        'rejected': all_reqs.filter(status=ChallengeAdoptionRequest.Status.REJECTED).count(),
    }

    paginator = Paginator(queryset, 15)
    page_obj = paginator.get_page(request.GET.get('page'))

    context = {
        'adoption_requests': page_obj.object_list,
        'page_obj': page_obj,
        'stats': stats,
        'status_filter': status_filter,
    }
    return render(request, 'universities/admin_adoption_queue.html', context)


@role_required([CustomUser.Role.ADMIN])
def admin_adoption_review_view(request, pk):
    """Platform administrator review station to approve or reject an adoption request."""
    adoption = get_object_or_404(
        ChallengeAdoptionRequest.objects.select_related('challenge', 'university', 'submitted_by'),
        pk=pk
    )

    if request.method == 'POST':
        form = AdoptionReviewForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                action = form.cleaned_data['action']
                notes = form.cleaned_data['review_notes']

                adoption.status = action
                adoption.reviewed_by = request.user
                adoption.review_notes = notes
                adoption.save(update_fields=['status', 'reviewed_by', 'review_notes', 'updated_at'])

                # If accepted, provision Collaboration Project Workspace and transition challenge to IN_PROGRESS
                if action == ChallengeAdoptionRequest.Status.APPROVED:
                    from collaboration.services import provision_project_for_adoption
                    project = provision_project_for_adoption(adoption)
                    messages.success(
                        request,
                        f"Adoption request by '{adoption.university.name}' for '{adoption.challenge.title}' has been APPROVED. Project workspace '{project.title}' is now In Progress."
                    )
                else:
                    messages.warning(
                        request,
                        f"Adoption request by '{adoption.university.name}' was REJECTED with notes recorded."
                    )

                return redirect('universities:admin_adoption_queue')
    else:
        initial = {'action': ChallengeAdoptionRequest.Status.APPROVED, 'review_notes': adoption.review_notes}
        form = AdoptionReviewForm(initial=initial)

    match_data = calculate_match_score(adoption.university, adoption.challenge)

    context = {
        'adoption': adoption,
        'university': adoption.university,
        'challenge': adoption.challenge,
        'form': form,
        'match_data': match_data,
    }
    return render(request, 'universities/admin_adoption_review.html', context)


@role_required([CustomUser.Role.ADMIN])
def admin_university_verification_queue_view(request):
    """Platform administrator review list for pending institutional accreditations."""
    status_filter = request.GET.get('status', UniversityProfile.VerificationStatus.PENDING)
    queryset = UniversityProfile.objects.order_by('-created_at')

    if status_filter:
        queryset = queryset.filter(verification_status=status_filter)

    all_unis = UniversityProfile.objects.all()
    stats = {
        'total': all_unis.count(),
        'pending': all_unis.filter(verification_status=UniversityProfile.VerificationStatus.PENDING).count(),
        'verified': all_unis.filter(verification_status=UniversityProfile.VerificationStatus.VERIFIED).count(),
        'rejected': all_unis.filter(verification_status=UniversityProfile.VerificationStatus.REJECTED).count(),
    }

    context = {
        'universities': queryset,
        'stats': stats,
        'status_filter': status_filter,
    }
    return render(request, 'universities/admin_verification_queue.html', context)


@role_required([CustomUser.Role.ADMIN])
def admin_university_verify_view(request, pk):
    """Platform administrator action to formally verify or reject an institutional profile."""
    university = get_object_or_404(UniversityProfile, pk=pk)

    if request.method == 'POST':
        form = UniversityVerificationForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                action = form.cleaned_data['action']
                university.verification_status = action
                university.save(update_fields=['verification_status', 'updated_at'])

                status_label = "VERIFIED" if action == UniversityProfile.VerificationStatus.VERIFIED else "REJECTED"
                messages.success(request, f"Institution '{university.name}' has been marked as {status_label}.")
                return redirect('universities:admin_verification_queue')
    else:
        form = UniversityVerificationForm(initial={'action': UniversityProfile.VerificationStatus.VERIFIED})

    return render(request, 'universities/admin_verify_action.html', {
        'university': university,
        'form': form
    })
