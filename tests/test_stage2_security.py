from django.test import TestCase, Client, RequestFactory
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError, PermissionDenied
from django.db import transaction

from accounts.models import UserProfile
from accounts.forms import UserRegistrationForm
from accounts.decorators import role_required
from accounts.permissions import (
    can_edit_challenge,
    can_access_project,
    can_adopt_challenges,
    can_edit_profile
)
from challenges.models import Category, Challenge, ChallengeAdoptionRequest
from universities.models import UniversityProfile
from collaboration.models import Project, Team, TeamMembership
import datetime

User = get_user_model()


class Stage2SecurityAndAuthorizationTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.factory = RequestFactory()

        # Citizen Submitter
        self.citizen = User.objects.create_user(
            email='citizen@ruralvoice.org',
            password='Password123#',
            full_name='Baban Patil',
            role=User.Role.CITIZEN
        )
        # Another Citizen
        self.other_citizen = User.objects.create_user(
            email='other@citizen.org',
            password='Password123#',
            full_name='Sunita Devi',
            role=User.Role.CITIZEN
        )
        # Student Innovator
        self.student = User.objects.create_user(
            email='student@engineering.edu',
            password='Password123#',
            full_name='Vikram Rao',
            role=User.Role.STUDENT
        )
        # Faculty Mentor
        self.faculty = User.objects.create_user(
            email='faculty@engineering.edu',
            password='Password123#',
            full_name='Dr. Arvind Joshi',
            role=User.Role.FACULTY
        )
        # University Administrator
        self.uni_admin = User.objects.create_user(
            email='admin@engineering.edu',
            password='Password123#',
            full_name='Dean Academic',
            role=User.Role.UNIVERSITY_ADMIN
        )
        # Superuser
        self.superuser = User.objects.create_superuser(
            email='super@sociosolve.gov.in',
            password='SuperSecretPass1!',
            full_name='Platform Root Admin'
        )

        # Standard Category
        self.category = Category.objects.create(
            name='Rural Agriculture',
            description='Agrarian technology & water challenges'
        )

    def test_student_cannot_access_admin_pages(self):
        """Security: Non-staff users (Students/Citizens) cannot access Django admin."""
        self.client.login(username='student@engineering.edu', password='Password123#')
        response = self.client.get('/admin/')
        # Django admin redirects non-staff authenticated users to /admin/login/?next=/admin/
        self.assertEqual(response.status_code, 302)
        self.assertIn('/admin/login/', response.url)

    def test_citizen_cannot_access_university_administration_view(self):
        """Security: Role-based decorator enforces 403 PermissionDenied for unauthorized roles."""
        @role_required([User.Role.UNIVERSITY_ADMIN])
        def dummy_uni_view(request):
            from django.http import HttpResponse
            return HttpResponse("University Portal Restricted Content")

        # Citizen attempt
        request = self.factory.get('/university-admin/')
        request.user = self.citizen
        with self.assertRaises(PermissionDenied):
            dummy_uni_view(request)

        # University Admin attempt
        request.user = self.uni_admin
        response = dummy_uni_view(request)
        self.assertEqual(response.status_code, 200)

    def test_users_cannot_edit_challenges_submitted_by_others(self):
        """Security: Only the submitter or an administrator can edit a challenge."""
        challenge = Challenge.objects.create(
            title='Groundwater Depletion in Ward 4',
            description='Aquifer dried out during peak summer.',
            category=self.category,
            submitter=self.citizen,
            location='Beed, Maharashtra'
        )
        # Submitter can edit
        self.assertTrue(can_edit_challenge(self.citizen, challenge))
        # Another citizen CANNOT edit
        self.assertFalse(can_edit_challenge(self.other_citizen, challenge))
        # Student CANNOT edit
        self.assertFalse(can_edit_challenge(self.student, challenge))
        # Superuser / Admin CAN edit
        self.assertTrue(can_edit_challenge(self.superuser, challenge))

    def test_unapproved_challenges_not_visible_in_public_listings(self):
        """Security: Unapproved or rejected submissions must NEVER appear in public feeds."""
        approved_ch = Challenge.objects.create(
            title='Solar Water Desalination Unit',
            description='Approved pilot challenge for arid zones.',
            category=self.category,
            submitter=self.citizen,
            location='Kutch, Gujarat',
            status=Challenge.Status.APPROVED
        )
        pending_ch = Challenge.objects.create(
            title='Unreviewed Hazardous Chemical Disposal',
            description='Pending review by safety board.',
            category=self.category,
            submitter=self.citizen,
            location='Vapi, Gujarat',
            status=Challenge.Status.PENDING_REVIEW
        )
        rejected_ch = Challenge.objects.create(
            title='Inappropriate Spam Submission',
            description='Spam text rejected by moderator.',
            category=self.category,
            submitter=self.citizen,
            location='Unknown',
            status=Challenge.Status.REJECTED,
            rejection_reason='Inappropriate content'
        )

        # QuerySet verification
        approved_qs = Challenge.objects.approved()
        self.assertIn(approved_ch, approved_qs)
        self.assertNotIn(pending_ch, approved_qs)
        self.assertNotIn(rejected_ch, approved_qs)

        # Public home page verification
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Solar Water Desalination Unit')
        self.assertNotContains(response, 'Unreviewed Hazardous Chemical Disposal')
        self.assertNotContains(response, 'Inappropriate Spam Submission')

    def test_unverified_universities_cannot_adopt_challenges(self):
        """Security: Universities pending verification cannot submit adoption requests."""
        challenge = Challenge.objects.create(
            title='Smart Drip Manifold',
            description='Automated valve controller.',
            category=self.category,
            submitter=self.citizen,
            location='Nashik, Maharashtra',
            status=Challenge.Status.APPROVED
        )
        unverified_uni = UniversityProfile.objects.create(
            name='Unverified Technical College',
            location='Nagpur',
            contact_email='contact@unverified.edu',
            verification_status=UniversityProfile.VerificationStatus.PENDING
        )

        # Adoption attempt by unverified university must fail model validation
        with self.assertRaises(ValidationError) as ctx:
            ChallengeAdoptionRequest.objects.create(
                challenge=challenge,
                university=unverified_uni,
                submitted_by=self.faculty,
                proposal='Proposal from unverified institution'
            )
        self.assertIn('university', ctx.exception.message_dict)

        # When verified, adoption request succeeds
        unverified_uni.verification_status = UniversityProfile.VerificationStatus.VERIFIED
        unverified_uni.save()

        verified_req = ChallengeAdoptionRequest.objects.create(
            challenge=challenge,
            university=unverified_uni,
            submitted_by=self.faculty,
            proposal='Valid proposal after accreditation'
        )
        self.assertIsNotNone(verified_req.id)

    def test_users_cannot_assign_themselves_privileged_roles(self):
        """Security: Public registration form rejects ADMIN role and strips staff/superuser flags."""
        form_data = {
            'full_name': 'Attacker Hacker',
            'email': 'attacker@darkweb.org',
            'phone_number': '+91 9000000000',
            'role': User.Role.ADMIN,
            'organization_name': 'Rogue Syndicate',
            'password': 'AttackPassword123!',
            'confirm_password': 'AttackPassword123!',
        }
        form = UserRegistrationForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn('role', form.errors)
        error_msg = str(form.errors['role'][0])
        self.assertTrue(
            "not one of the available choices" in error_msg or "cannot be self-registered" in error_msg
        )

    def test_users_cannot_edit_other_users_profiles(self):
        """Security: Users can only view and update their own profile; cannot alter others."""
        self.client.login(username='citizen@ruralvoice.org', password='Password123#')
        # Attempt to post updates
        self.client.post(reverse('accounts:profile'), {
            'full_name': 'Baban Patil (Updated)',
            'phone_number': '+91 98220 11111',
            'designation': 'Community Secretary',
            'city': 'Pune',
            'state': 'Maharashtra',
        })
        self.citizen.refresh_from_db()
        self.assertEqual(self.citizen.full_name, 'Baban Patil (Updated)')

        # Other citizen's profile must remain completely unchanged
        self.other_citizen.refresh_from_db()
        self.assertEqual(self.other_citizen.full_name, 'Sunita Devi')
        self.assertFalse(can_edit_profile(self.citizen, self.other_citizen.profile))

    def test_unauthorized_users_cannot_access_private_project_workspaces(self):
        """Security: Private project workspace authorization checks."""
        challenge = Challenge.objects.create(
            title='Village Microgrid Solar Monitoring',
            description='Telemetry project for rural energy.',
            category=self.category,
            submitter=self.citizen,
            location='Raigad, Maharashtra'
        )
        uni = UniversityProfile.objects.create(
            user=self.uni_admin,
            name='Government College of Engineering',
            location='Karad',
            contact_email='dean@gcek.ac.in',
            verification_status=UniversityProfile.VerificationStatus.VERIFIED
        )
        project = Project.objects.create(
            title='Raigad Solar Telemetry Squad',
            challenge=challenge,
            university=uni,
            description='IoT telemetry system.',
            faculty_mentor=self.faculty,
            start_date=datetime.date(2026, 3, 1)
        )
        team = Team.objects.create(project=project, name='Solar Team 1', leader=self.student)
        TeamMembership.objects.create(
            team=team,
            user=self.student,
            role_in_team='Lead Firmware Architect',
            status=TeamMembership.Status.ACTIVE
        )

        # Faculty mentor has access
        self.assertTrue(can_access_project(self.faculty, project))
        # Active student squad member has access
        self.assertTrue(can_access_project(self.student, project))
        # University admin has access
        self.assertTrue(can_access_project(self.uni_admin, project))
        # Platform superuser has access
        self.assertTrue(can_access_project(self.superuser, project))

        # Unrelated citizen CANNOT access private project workspace
        self.assertFalse(can_access_project(self.citizen, project))
        # Other citizen CANNOT access private project workspace
        self.assertFalse(can_access_project(self.other_citizen, project))

    def test_open_redirect_protection_in_login(self):
        """Security: Login view rejects unsafe external redirect URLs."""
        # Unsafe external URL
        unsafe_response = self.client.post(
            reverse('accounts:login') + '?next=https://malicious-external-phishing.com/steal-creds',
            {'email': 'citizen@ruralvoice.org', 'password': 'Password123#'}
        )
        self.assertEqual(unsafe_response.status_code, 302)
        # Must redirect safely to internal profile/dashboard, NOT to external host
        self.assertNotIn('malicious-external-phishing.com', unsafe_response.url)
        self.assertTrue(
            reverse('dashboard:home') in unsafe_response.url or reverse('accounts:profile') in unsafe_response.url
        )

        self.client.logout()

        # Safe internal URL
        safe_response = self.client.post(
            reverse('accounts:login') + '?next=/accounts/profile/',
            {'email': 'citizen@ruralvoice.org', 'password': 'Password123#'}
        )
        self.assertEqual(safe_response.status_code, 302)
        self.assertEqual(safe_response.url, '/accounts/profile/')
