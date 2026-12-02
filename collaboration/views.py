from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.contrib import messages
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from .models import Project, Team, TeamMembership, Milestone, ProgressUpdate
from .forms import ProgressUpdateForm, ProjectStatusForm, MilestoneCreateForm, AddTeamMemberForm
from .services import provision_project_for_adoption
from challenges.models import Challenge, ChallengeAdoptionRequest
from accounts.models import CustomUser
from accounts.permissions import can_access_project, get_user_university


UNIVERSITY_SCOPED_ROLES = [
    CustomUser.Role.UNIVERSITY_ADMIN,
    CustomUser.Role.FACULTY,
    CustomUser.Role.STUDENT,
]


def _can_manage_project(user, project):
    """Only Platform Admins, the University Admin, or the Faculty Mentor / Team Leader can manage status and squad."""
    if not user.is_authenticated:
        return False
    if user.is_superuser or user.is_staff or user.role == CustomUser.Role.ADMIN:
        return True
    if project.university.user_id == user.id:
        return True
    if project.faculty_mentor_id == user.id:
        return True
    if hasattr(project, 'team') and project.team.leader_id == user.id:
        return True
    return False


def project_list_view(request):
    """Directory of university-led R&D projects, scoped to the user's university for academic roles."""
    queryset = Project.objects.select_related('challenge', 'challenge__category', 'university', 'faculty_mentor').order_by('-created_at')

    scoped_university = None
    unassigned_academic_user = False
    if request.user.is_authenticated and request.user.role in UNIVERSITY_SCOPED_ROLES:
        scoped_university = get_user_university(request.user)
        if scoped_university:
            queryset = queryset.filter(university=scoped_university)
        else:
            queryset = queryset.none()
            unassigned_academic_user = True

    query = request.GET.get('q', '').strip()
    if query:
        queryset = queryset.filter(
            Q(title__icontains=query) |
            Q(description__icontains=query) |
            Q(university__name__icontains=query) |
            Q(challenge__location__icontains=query)
        )

    status_filter = request.GET.get('status', '').strip()
    if status_filter in Project.Status.values:
        queryset = queryset.filter(status=status_filter)

    paginator = Paginator(queryset, 9)
    page_obj = paginator.get_page(request.GET.get('page'))

    context = {
        'projects': page_obj,
        'page_obj': page_obj,
        'query': query,
        'selected_status': status_filter,
        'status_choices': Project.Status.choices,
        'total_projects': queryset.count(),
        'scoped_university': scoped_university,
        'unassigned_academic_user': unassigned_academic_user,
    }
    return render(request, 'collaboration/project_list.html', context)


def project_detail_view(request, slug):
    """Collaborative Project Workspace: milestones, progress timeline, squad roster, and completion controls."""
    project = get_object_or_404(
        Project.objects.select_related('challenge', 'challenge__category', 'university', 'faculty_mentor'),
        slug=slug
    )
    if request.user.is_authenticated and request.user.role in UNIVERSITY_SCOPED_ROLES:
        user_uni = get_user_university(request.user)
        if not user_uni or project.university_id != user_uni.id:
            raise PermissionDenied("You can only view and participate in projects adopted by your own university.")
    team = getattr(project, 'team', None)
    memberships = team.memberships.select_related('user').order_by('-is_leader', 'joined_at') if team else []
    active_members = [m for m in memberships if m.status == TeamMembership.Status.ACTIVE]
    pending_members = [m for m in memberships if m.status == TeamMembership.Status.PENDING]

    milestones = project.milestones.all()
    completed_milestones_count = milestones.filter(is_completed=True).count()
    progress_updates = project.progress_updates.select_related('author').all()
    sponsorships = project.sponsorships.select_related('industry').all()

    has_workspace_access = can_access_project(request.user, project)
    is_manager = _can_manage_project(request.user, project)

    user_membership = None
    if request.user.is_authenticated and team:
        user_membership = team.memberships.filter(user=request.user).first()

    context = {
        'project': project,
        'challenge': project.challenge,
        'university': project.university,
        'team': team,
        'active_members': active_members,
        'pending_members': pending_members,
        'milestones': milestones,
        'completed_milestones_count': completed_milestones_count,
        'total_milestones_count': milestones.count(),
        'progress_updates': progress_updates,
        'sponsorships': sponsorships,
        'has_workspace_access': has_workspace_access,
        'is_manager': is_manager,
        'user_membership': user_membership,
        'update_form': ProgressUpdateForm(initial={'progress_percentage': project.progress_percentage}),
        'status_form': ProjectStatusForm(initial={'status': project.status, 'outcome_summary': project.outcome_summary}),
        'milestone_form': MilestoneCreateForm(),
        'member_form': AddTeamMemberForm(),
    }
    return render(request, 'collaboration/project_detail.html', context)


@login_required
def launch_project_from_adoption_view(request, adoption_id):
    """Provisions a Project Workspace for an already-approved adoption request."""
    adoption = get_object_or_404(
        ChallengeAdoptionRequest.objects.select_related('challenge', 'university'),
        pk=adoption_id
    )
    if adoption.status != ChallengeAdoptionRequest.Status.APPROVED:
        messages.error(request, "Only approved adoption requests can launch a project workspace.")
        return redirect('universities:dashboard')

    is_allowed = (
        request.user.is_superuser
        or request.user.role == CustomUser.Role.ADMIN
        or adoption.university.user_id == request.user.id
        or adoption.submitted_by_id == request.user.id
    )
    if not is_allowed:
        raise PermissionDenied("You are not authorized to launch this project workspace.")

    project = provision_project_for_adoption(adoption)
    messages.success(request, f"Project workspace '{project.title}' is now active and In Progress.")
    return redirect('collaboration:project_detail', slug=project.slug)


@login_required
@require_POST
def toggle_milestone_view(request, slug, milestone_id):
    """Marks a project milestone complete/incomplete and recalculates project completion percentage."""
    project = get_object_or_404(Project.objects.select_related('challenge', 'university'), slug=slug)
    if not can_access_project(request.user, project):
        raise PermissionDenied("You do not have access to modify milestones for this project.")

    milestone = get_object_or_404(Milestone, pk=milestone_id, project=project)
    with transaction.atomic():
        milestone.is_completed = not milestone.is_completed
        milestone.completed_at = timezone.now() if milestone.is_completed else None
        milestone.save(update_fields=['is_completed', 'completed_at', 'updated_at'])

        total = project.milestones.count()
        done = project.milestones.filter(is_completed=True).count()
        if total > 0:
            project.progress_percentage = int((done / total) * 100)
            project.save(update_fields=['progress_percentage', 'updated_at'])

    messages.success(request, f"Milestone '{milestone.title}' marked as {'completed' if milestone.is_completed else 'pending'}.")
    return redirect('collaboration:project_detail', slug=project.slug)


@login_required
@require_POST
def add_milestone_view(request, slug):
    """Adds a custom milestone to a project workspace."""
    project = get_object_or_404(Project, slug=slug)
    if not _can_manage_project(request.user, project):
        raise PermissionDenied("Only project managers or faculty mentors can add milestones.")

    form = MilestoneCreateForm(request.POST)
    if form.is_valid():
        milestone = form.save(commit=False)
        milestone.project = project
        milestone.stage_order = project.milestones.count() + 1
        milestone.save()
        messages.success(request, f"Milestone '{milestone.title}' added.")
    else:
        messages.error(request, "Could not add milestone. Please check the fields.")
    return redirect('collaboration:project_detail', slug=project.slug)


@login_required
@require_POST
def add_progress_update_view(request, slug):
    """Logs a technical progress update and updates overall completion percentage."""
    project = get_object_or_404(Project, slug=slug)
    if not can_access_project(request.user, project):
        raise PermissionDenied("Only team members, faculty mentors, or administrators can post updates.")

    form = ProgressUpdateForm(request.POST, request.FILES)
    if form.is_valid():
        with transaction.atomic():
            update = form.save(commit=False)
            update.project = project
            update.author = request.user
            update.save()

            project.progress_percentage = update.progress_percentage
            if project.status == Project.Status.PLANNING and update.progress_percentage > 0:
                project.status = Project.Status.ACTIVE
            project.save(update_fields=['progress_percentage', 'status', 'updated_at'])

        messages.success(request, "Progress update published to the project timeline.")
    else:
        messages.error(request, "Please correct the errors in the progress update form.")
    return redirect('collaboration:project_detail', slug=project.slug)


@login_required
@require_POST
def update_project_status_view(request, slug):
    """Updates project lifecycle status and synchronizes parent Challenge status (IN_PROGRESS / COMPLETED)."""
    project = get_object_or_404(Project.objects.select_related('challenge', 'university'), slug=slug)
    if not _can_manage_project(request.user, project):
        raise PermissionDenied("Only project managers, faculty mentors, or platform administrators can change project status.")

    form = ProjectStatusForm(request.POST)
    if form.is_valid():
        new_status = form.cleaned_data['status']
        outcome = form.cleaned_data['outcome_summary'].strip()

        with transaction.atomic():
            project.status = new_status
            if outcome:
                project.outcome_summary = outcome

            if new_status == Project.Status.COMPLETED:
                project.progress_percentage = 100
                project.actual_completion_date = timezone.now().date()
                if project.challenge.status != Challenge.Status.COMPLETED:
                    # Ensure valid transition path IN_PROGRESS -> COMPLETED
                    if project.challenge.status in [Challenge.Status.APPROVED, Challenge.Status.OPEN_FOR_COLLABORATION]:
                        project.challenge.status = Challenge.Status.IN_PROGRESS
                        project.challenge.save(update_fields=['status', 'updated_at'])
                    project.challenge.status = Challenge.Status.COMPLETED
                    project.challenge.save(update_fields=['status', 'updated_at'])
            else:
                project.actual_completion_date = None
                if project.challenge.status in [Challenge.Status.APPROVED, Challenge.Status.OPEN_FOR_COLLABORATION, Challenge.Status.COMPLETED]:
                    project.challenge.status = Challenge.Status.IN_PROGRESS
                    project.challenge.save(update_fields=['status', 'updated_at'])

            project.save()
        messages.success(request, f"Project status updated to '{project.get_status_display()}' and synced with challenge.")
    else:
        for err in form.non_field_errors():
            messages.error(request, err)
        if not form.non_field_errors():
            messages.error(request, "Invalid project status update.")

    return redirect('collaboration:project_detail', slug=project.slug)


@login_required
@require_POST
def add_team_member_view(request, slug):
    """Adds a registered student or faculty member directly to the project squad."""
    project = get_object_or_404(Project, slug=slug)
    if not _can_manage_project(request.user, project):
        raise PermissionDenied("Only project managers or faculty mentors can add squad members.")

    team, _ = Team.objects.get_or_create(
        project=project,
        defaults={'name': f"{project.university.code or project.university.name} Squad"[:255], 'leader': request.user}
    )

    form = AddTeamMemberForm(request.POST)
    if form.is_valid():
        member_user = form.cleaned_data['email']
        role_in_team = form.cleaned_data['role_in_team']
        membership, created = TeamMembership.objects.update_or_create(
            team=team,
            user=member_user,
            defaults={'role_in_team': role_in_team, 'status': TeamMembership.Status.ACTIVE}
        )
        if member_user.role == CustomUser.Role.FACULTY and not project.faculty_mentor:
            project.faculty_mentor = member_user
            project.save(update_fields=['faculty_mentor', 'updated_at'])
        messages.success(request, f"{member_user.full_name} added to squad as '{role_in_team}'.")
    else:
        for field_errors in form.errors.values():
            for err in field_errors:
                messages.error(request, err)

    return redirect('collaboration:project_detail', slug=project.slug)


@login_required
@require_POST
def request_join_team_view(request, slug):
    """Allows a student or faculty member from the same university to request joining an adopted project squad."""
    project = get_object_or_404(Project, slug=slug)
    user_uni = get_user_university(request.user)
    if request.user.role not in UNIVERSITY_SCOPED_ROLES or not user_uni or project.university_id != user_uni.id:
        raise PermissionDenied("You can only request to join projects adopted by your own university.")
    team, _ = Team.objects.get_or_create(
        project=project,
        defaults={'name': f"{project.university.code or project.university.name} Squad"[:255]}
    )
    membership, created = TeamMembership.objects.get_or_create(
        team=team,
        user=request.user,
        defaults={
            'role_in_team': 'Faculty Mentor' if request.user.role == CustomUser.Role.FACULTY else 'Student Researcher',
            'status': TeamMembership.Status.PENDING,
        }
    )
    if created:
        messages.success(request, "Your request to join the project squad has been submitted for approval.")
    else:
        messages.info(request, f"Your squad membership status is currently: {membership.get_status_display()}.")
    return redirect('collaboration:project_detail', slug=project.slug)


@login_required
@require_POST
def manage_membership_view(request, slug, membership_id):
    """Approve or remove a squad membership request."""
    project = get_object_or_404(Project, slug=slug)
    if not _can_manage_project(request.user, project):
        raise PermissionDenied("Only project managers or faculty mentors can manage squad memberships.")

    membership = get_object_or_404(TeamMembership, pk=membership_id, team__project=project)
    action = request.POST.get('action')
    if action == 'approve':
        membership.status = TeamMembership.Status.ACTIVE
        membership.save(update_fields=['status'])
        messages.success(request, f"{membership.user.full_name} approved into the squad.")
    elif action == 'remove':
        membership.status = TeamMembership.Status.REMOVED
        membership.save(update_fields=['status'])
        messages.warning(request, f"{membership.user.full_name} removed from the squad.")
    return redirect('collaboration:project_detail', slug=project.slug)
