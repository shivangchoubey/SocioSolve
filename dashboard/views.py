from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from challenges.models import Challenge
from universities.models import UniversityProfile
from collaboration.models import Project
from accounts.models import CustomUser
from accounts.permissions import get_user_university


@login_required
def dashboard_home_view(request):
    """
    Main authenticated platform dashboard integrating live database statistics
    for societal challenges, active university projects, and user submissions.
    """
    # Live database challenge metrics
    all_challenges = Challenge.objects.all()
    challenge_stats = {
        'total': all_challenges.count(),
        'pending': all_challenges.filter(status=Challenge.Status.PENDING_REVIEW).count(),
        'approved': all_challenges.filter(status=Challenge.Status.APPROVED).count(),
        'open_for_collab': all_challenges.filter(status=Challenge.Status.OPEN_FOR_COLLABORATION).count(),
        'in_progress': all_challenges.filter(status=Challenge.Status.IN_PROGRESS).count(),
        'completed': all_challenges.filter(status=Challenge.Status.COMPLETED).count(),
        'rejected': all_challenges.filter(status=Challenge.Status.REJECTED).count(),
    }

    # User personal submissions
    user_submissions = Challenge.objects.filter(submitter=request.user).select_related('category').order_by('-created_at')[:5]

    # Recent platform verified challenges (strictly public, never exposes pending or rejected)
    recent_approved = Challenge.objects.public_visible().select_related('category', 'submitter').order_by('-created_at')[:4]

    user_university = get_user_university(request.user)
    university_projects = Project.objects.none()
    if user_university and request.user.role in [CustomUser.Role.UNIVERSITY_ADMIN, CustomUser.Role.FACULTY, CustomUser.Role.STUDENT]:
        university_projects = Project.objects.filter(university=user_university).select_related('challenge', 'university').order_by('-created_at')[:6]

    context = {
        'challenge_stats': challenge_stats,
        'user_submissions': user_submissions,
        'recent_approved': recent_approved,
        'user_university': user_university,
        'university_projects': university_projects,
        'user': request.user,
    }
    return render(request, 'dashboard/dashboard_home.html', context)
