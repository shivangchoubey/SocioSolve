"""
SocioSolve Permission & Authorization Enforcement
Provides object-level and role-level authorization helpers.
"""

def get_user_university(user):
    """Returns the UniversityProfile associated with a University Admin, Faculty, or Student."""
    if not user.is_authenticated:
        return None
    if getattr(user, 'university_id', None):
        return user.university
    from universities.models import UniversityProfile
    return UniversityProfile.objects.filter(user=user).first()


def can_edit_challenge(user, challenge):
    """Only the submitter or a platform administrator can edit/delete a challenge."""
    if not user.is_authenticated:
        return False
    if user.is_superuser or user.is_staff or user.role == 'ADMIN':
        return True
    return challenge.submitter_id == user.id


def can_access_project(user, project):
    """
    Project workspaces are restricted to:
    - Superusers / Admins
    - The assigned Faculty Mentor
    - The University Administrator
    - Active Team squad members
    """
    if not user.is_authenticated:
        return False
    if user.is_superuser or user.is_staff or user.role == 'ADMIN':
        return True
    if project.faculty_mentor_id == user.id:
        return True
    if hasattr(project, 'university') and project.university.user_id == user.id:
        return True
    if hasattr(project, 'team'):
        return project.team.memberships.filter(user=user, status='ACTIVE').exists()
    return False


def can_adopt_challenges(user, university):
    """Only verified universities and their authorized admins can adopt challenges."""
    if not user.is_authenticated:
        return False
    if university.verification_status != 'VERIFIED':
        return False
    if user.is_superuser or user.role == 'ADMIN':
        return True
    return university.user_id == user.id or user.role in ['UNIVERSITY_ADMIN', 'FACULTY']


def can_edit_profile(user, target_profile):
    """Users can only modify their own profile unless they are platform administrators."""
    if not user.is_authenticated:
        return False
    if user.is_superuser or user.role == 'ADMIN':
        return True
    return target_profile.user_id == user.id


def can_manage_university(user, university):
    """Only the designated University Administrator or a platform administrator can manage institutional profile, departments, and expertise."""
    if not user.is_authenticated:
        return False
    if user.is_superuser or user.is_staff or user.role == 'ADMIN':
        return True
    return university.user_id == user.id


def can_verify_university(user):
    """Only platform administrators can verify or reject university institutional profiles."""
    if not user.is_authenticated:
        return False
    return user.is_superuser or user.is_staff or user.role == 'ADMIN'
