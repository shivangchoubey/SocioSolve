from datetime import timedelta
from django.utils import timezone
from django.db import transaction

from .models import Project, Team, TeamMembership, Milestone
from challenges.models import Challenge


@transaction.atomic
def provision_project_for_adoption(adoption):
    """
    Creates or retrieves the Collaboration Project, Team, and default Milestones
    for an approved ChallengeAdoptionRequest, and transitions the Challenge to IN_PROGRESS.
    """
    challenge = adoption.challenge
    university = adoption.university

    # Transition challenge to IN_PROGRESS if currently APPROVED or OPEN_FOR_COLLABORATION
    if challenge.status in [Challenge.Status.APPROVED, Challenge.Status.OPEN_FOR_COLLABORATION]:
        challenge.status = Challenge.Status.IN_PROGRESS
        challenge.save(update_fields=['status', 'updated_at'])

    duration_months = adoption.estimated_duration_months or 6
    start_date = timezone.now().date()
    expected_date = start_date + timedelta(days=30 * duration_months)

    mentor = adoption.submitted_by if adoption.submitted_by and adoption.submitted_by.role in ['FACULTY', 'UNIVERSITY_ADMIN', 'ADMIN'] else university.user

    project, created = Project.objects.get_or_create(
        challenge=challenge,
        defaults={
            'title': challenge.title,
            'university': university,
            'description': adoption.proposal,
            'faculty_mentor': mentor,
            'start_date': start_date,
            'expected_completion_date': expected_date,
            'status': Project.Status.ACTIVE,
            'progress_percentage': 0,
        }
    )

    team_name = f"{university.code or university.name} Squad"
    team, _ = Team.objects.get_or_create(
        project=project,
        defaults={
            'name': team_name[:255],
            'leader': mentor,
        }
    )

    if mentor:
        TeamMembership.objects.get_or_create(
            team=team,
            user=mentor,
            defaults={
                'role_in_team': 'Faculty Mentor' if mentor.role == 'FACULTY' else 'Project Lead',
                'is_leader': True,
                'status': TeamMembership.Status.ACTIVE,
            }
        )

    if not project.milestones.exists():
        for idx, title in enumerate(Milestone.DEFAULT_MILESTONES, start=1):
            Milestone.objects.create(
                project=project,
                title=title,
                stage_order=idx,
            )

    return project
