from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from challenges.models import Challenge
from universities.models import UniversityProfile
from collaboration.models import Project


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

    context = {
        'challenge_stats': challenge_stats,
        'user_submissions': user_submissions,
        'recent_approved': recent_approved,
        'user': request.user,
    }
    return render(request, 'dashboard/dashboard_home.html', context)
