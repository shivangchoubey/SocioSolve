import os
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.core.exceptions import PermissionDenied
from django.contrib import messages
from django.db.models import Q, Count
from django.urls import reverse

from .models import Challenge, ChallengeAttachment, Category
from .forms import ChallengeSubmissionForm, ChallengeUpdateForm, ChallengeAdminReviewForm
from .validators import generate_safe_filename
from accounts.models import CustomUser
from accounts.decorators import role_required
from accounts.permissions import can_edit_challenge


def challenge_list_view(request):
    """
    Public discovery page for societal challenges.
    Only approved / active challenges are displayed.
    Provides keyword search, category, location, priority filters, and pagination.
    """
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
    elif sort == 'priority':
        queryset = queryset.order_by('priority', '-created_at')
    else:
        queryset = queryset.order_by('-created_at')

    # Pagination: 9 challenges per page
    paginator = Paginator(queryset, 9)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    categories = Category.objects.annotate(ch_count=Count('challenges')).order_by('name')

    context = {
        'page_obj': page_obj,
        'challenges': page_obj.object_list,
        'categories': categories,
        'query': query,
        'selected_category': category_slug,
        'selected_priority': priority,
        'selected_location': location,
        'selected_sort': sort,
        'total_results': paginator.count,
    }
    return render(request, 'challenges/challenge_list.html', context)


def challenge_detail_view(request, slug):
    """
    Detail page for a specific challenge.
    Supports lookup by unique slug or numeric primary key ID.
    Enforces privacy: unapproved challenges can only be viewed by author or staff.
    """
    qs = Challenge.objects.select_related('category', 'submitter')
    if str(slug).isdigit():
        challenge = get_object_or_404(qs, Q(id=int(slug)) | Q(slug=slug))
    else:
        challenge = get_object_or_404(qs, slug=slug)

    # Visibility check: unapproved and rejected challenges are private
    is_author = request.user.is_authenticated and (request.user.id == challenge.submitter_id)
    is_admin = request.user.is_authenticated and (request.user.is_staff or request.user.role == CustomUser.Role.ADMIN)

    if not challenge.is_publicly_visible:
        if not (is_author or is_admin):
            raise PermissionDenied("This challenge is currently undergoing administrative review and is not publicly accessible.")

    attachments = challenge.attachments.all()
    adoption_requests = challenge.adoption_requests.select_related('university', 'submitted_by').all()

    # Determine if user is eligible to apply for adoption (University Admin / Faculty)
    can_request_adoption = False
    if request.user.is_authenticated:
        if request.user.role in [CustomUser.Role.UNIVERSITY_ADMIN, CustomUser.Role.FACULTY]:
            can_request_adoption = True

    context = {
        'challenge': challenge,
        'attachments': attachments,
        'adoption_requests': adoption_requests,
        'is_author': is_author,
        'is_admin': is_admin,
        'can_request_adoption': can_request_adoption,
    }
    return render(request, 'challenges/challenge_detail.html', context)


@login_required
def challenge_submit_view(request):
    """
    Submits a new societal challenge.
    Automatically assigns submitter = request.user and status = PENDING_REVIEW.
    Handles optional document attachments.
    """
    if request.method == 'POST':
        form = ChallengeSubmissionForm(request.POST, request.FILES)
        if form.is_valid():
            challenge = form.save(commit=False)
            challenge.submitter = request.user
            challenge.status = Challenge.Status.PENDING_REVIEW
            if challenge.image:
                challenge.image.name = generate_safe_filename(challenge.image.name, prefix='cover')
            challenge.save()

            # Handle optional supporting attachment
            attachment_file = form.cleaned_data.get('attachment')
            if attachment_file:
                title = form.cleaned_data.get('attachment_title') or attachment_file.name
                ext = os.path.splitext(attachment_file.name)[1].lstrip('.').upper()
                attachment_file.name = generate_safe_filename(attachment_file.name, prefix='doc')
                ChallengeAttachment.objects.create(
                    challenge=challenge,
                    file=attachment_file,
                    title=title,
                    file_type=ext
                )

            messages.success(
                request,
                f"Your challenge '{challenge.title}' was successfully submitted! It has entered administrative review."
            )
            return redirect('challenges:my_challenges')
        else:
            messages.error(request, "Please correct the errors in the challenge submission form.")
    else:
        form = ChallengeSubmissionForm()

    return render(request, 'challenges/challenge_form.html', {'form': form})


@login_required
def my_challenges_view(request):
    """
    Authenticated dashboard section for submitters to track their challenges,
    view administrative review feedback, and initiate edits or deletions.
    """
    user_challenges = Challenge.objects.filter(submitter=request.user).select_related('category').order_by('-created_at')

    # Summary statistics for user
    total_count = user_challenges.count()
    pending_count = user_challenges.filter(status=Challenge.Status.PENDING_REVIEW).count()
    approved_count = user_challenges.filter(status__in=[Challenge.Status.APPROVED, Challenge.Status.OPEN_FOR_COLLABORATION, Challenge.Status.IN_PROGRESS, Challenge.Status.COMPLETED]).count()
    rejected_count = user_challenges.filter(status=Challenge.Status.REJECTED).count()

    context = {
        'challenges': user_challenges,
        'total_count': total_count,
        'pending_count': pending_count,
        'approved_count': approved_count,
        'rejected_count': rejected_count,
    }
    return render(request, 'challenges/my_challenges.html', context)


@login_required
def challenge_edit_view(request, slug):
    """
    Allows challenge owners to edit their submission.
    Forbidden if an active project workspace is attached, or if unauthorized.
    """
    challenge = get_object_or_404(Challenge, slug=slug)

    if not can_edit_challenge(request.user, challenge):
        raise PermissionDenied("You do not possess permission to edit this challenge.")

    # Guard: prevent editing if project is active
    if hasattr(challenge, 'project'):
        messages.error(request, "This challenge already possesses an active university project workspace and cannot be edited directly.")
        return redirect('challenges:detail', slug=challenge.slug)

    if request.method == 'POST':
        form = ChallengeUpdateForm(request.POST, request.FILES, instance=challenge)
        if form.is_valid():
            updated_challenge = form.save(commit=False)
            if updated_challenge.image and 'image' in request.FILES:
                updated_challenge.image.name = generate_safe_filename(updated_challenge.image.name, prefix='cover')
            # If it was rejected, editing re-submits it to review
            if updated_challenge.status == Challenge.Status.REJECTED:
                updated_challenge.status = Challenge.Status.PENDING_REVIEW
                updated_challenge.rejection_reason = ""
            updated_challenge.save()
            messages.success(request, f"Challenge '{updated_challenge.title}' was successfully updated.")
            return redirect('challenges:detail', slug=updated_challenge.slug)
        else:
            messages.error(request, "Please review the form errors below.")
    else:
        form = ChallengeUpdateForm(instance=challenge)

    return render(request, 'challenges/challenge_edit.html', {
        'form': form,
        'challenge': challenge,
    })


@login_required
def challenge_delete_view(request, slug):
    """
    Allows challenge owners or administrators to safely delete a challenge.
    Protected against deletion if a project workspace exists.
    """
    challenge = get_object_or_404(Challenge, slug=slug)

    if not can_edit_challenge(request.user, challenge):
        raise PermissionDenied("You do not possess permission to delete this challenge.")

    # Guard: prevent deletion if project is active
    if hasattr(challenge, 'project'):
        messages.error(request, "Cannot delete a challenge with an established project workspace.")
        return redirect('challenges:detail', slug=challenge.slug)

    if request.method == 'POST':
        title = challenge.title
        challenge.delete()
        messages.info(request, f"Challenge '{title}' was permanently deleted.")
        return redirect('challenges:my_challenges')

    return render(request, 'challenges/challenge_confirm_delete.html', {'challenge': challenge})


@role_required([CustomUser.Role.ADMIN])
def admin_challenge_review_list_view(request):
    """
    Administrative overview of all submissions awaiting review or historical evaluation.
    """
    status_filter = request.GET.get('status', Challenge.Status.PENDING_REVIEW)
    category_filter = request.GET.get('category', '')
    priority_filter = request.GET.get('priority', '')

    queryset = Challenge.objects.select_related('category', 'submitter').order_by('-created_at')

    if status_filter:
        queryset = queryset.filter(status=status_filter)
    if category_filter:
        queryset = queryset.filter(category__slug=category_filter)
    if priority_filter:
        queryset = queryset.filter(priority=priority_filter)

    # Statistics for header
    all_challenges = Challenge.objects.all()
    stats = {
        'total': all_challenges.count(),
        'pending': all_challenges.filter(status=Challenge.Status.PENDING_REVIEW).count(),
        'approved': all_challenges.filter(status=Challenge.Status.APPROVED).count(),
        'open_collab': all_challenges.filter(status=Challenge.Status.OPEN_FOR_COLLABORATION).count(),
        'rejected': all_challenges.filter(status=Challenge.Status.REJECTED).count(),
    }

    paginator = Paginator(queryset, 15)
    page_obj = paginator.get_page(request.GET.get('page'))

    categories = Category.objects.all().order_by('name')

    context = {
        'challenges': page_obj.object_list,
        'page_obj': page_obj,
        'stats': stats,
        'status_filter': status_filter,
        'category_filter': category_filter,
        'priority_filter': priority_filter,
        'categories': categories,
        'priorities': Challenge.Priority.choices,
        'statuses': Challenge.Status.choices,
    }
    return render(request, 'challenges/admin_review_list.html', context)


@role_required([CustomUser.Role.ADMIN])
def admin_challenge_review_detail_view(request, slug):
    """
    Administrator detail view to inspect and officially approve or reject a challenge.
    """
    challenge = get_object_or_404(Challenge.objects.select_related('category', 'submitter'), slug=slug)

    if request.method == 'POST':
        form = ChallengeAdminReviewForm(request.POST)
        if form.is_valid():
            action = form.cleaned_data['action']
            if action == ChallengeAdminReviewForm.Action.APPROVE:
                challenge.status = Challenge.Status.APPROVED
                challenge.rejection_reason = ""
                messages.success(request, f"Challenge '{challenge.title}' has been APPROVED and published to discovery.")
            elif action == ChallengeAdminReviewForm.Action.OPEN_COLLAB:
                challenge.status = Challenge.Status.OPEN_FOR_COLLABORATION
                challenge.rejection_reason = ""
                messages.success(request, f"Challenge '{challenge.title}' is now OPEN FOR UNIVERSITY COLLABORATION.")
            elif action == ChallengeAdminReviewForm.Action.REJECT:
                challenge.status = Challenge.Status.REJECTED
                challenge.rejection_reason = form.cleaned_data['rejection_reason']
                messages.warning(request, f"Challenge '{challenge.title}' was REJECTED with feedback recorded.")

            challenge.save(update_fields=['status', 'rejection_reason', 'updated_at'])
            return redirect('challenges:admin_review_list')
    else:
        initial = {'action': ChallengeAdminReviewForm.Action.APPROVE}
        form = ChallengeAdminReviewForm(initial=initial)

    attachments = challenge.attachments.all()

    context = {
        'challenge': challenge,
        'attachments': attachments,
        'form': form,
    }
    return render(request, 'challenges/admin_review_detail.html', context)
