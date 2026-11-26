from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.db.utils import IntegrityError
from django.core.exceptions import ValidationError
from django.db import transaction
from decimal import Decimal
import datetime

from accounts.models import UserProfile
from challenges.models import Category, Challenge, ChallengeAttachment, ChallengeAdoptionRequest
from universities.models import UniversityProfile, Department, UniversityExpertise
from collaboration.models import Project, Team, TeamMembership, Milestone, ProgressUpdate
from partnerships.models import IndustryProfile, PartnershipRequest, Sponsorship

User = get_user_model()


class Stage2DatabaseAndAuthTests(TestCase):
    def setUp(self):
        self.client = Client()
        # Create standard test users
        self.citizen = User.objects.create_user(
            email='citizen@ruralimpact.org',
            password='Password123#',
            full_name='Ramesh Kulkarni',
            role=User.Role.CITIZEN,
            organization_name='Gram Vikas Sangha'
        )
        self.uni_admin = User.objects.create_user(
            email='dean@iitb.ac.in',
            password='Password123#',
            full_name='Prof. Swati Sen',
            role=User.Role.UNIVERSITY_ADMIN,
            organization_name='IIT Bombay'
        )
        self.student = User.objects.create_user(
            email='student@iitb.ac.in',
            password='Password123#',
            full_name='Aarav Mehta',
            role=User.Role.STUDENT,
            organization_name='IIT Bombay'
        )
        self.industry_user = User.objects.create_user(
            email='techlead@solaris.com',
            password='Password123#',
            full_name='Vikram Adani',
            role=User.Role.INDUSTRY,
            organization_name='Solaris Energy Ltd'
        )

    def test_custom_user_creation_and_fields(self):
        """Verify custom user fields, email identifier, and default profile creation."""
        self.assertEqual(self.citizen.email, 'citizen@ruralimpact.org')
        self.assertEqual(self.citizen.get_role_display(), 'Citizen / Problem Submitter')
        self.assertTrue(hasattr(self.citizen, 'profile'))
        self.assertIsInstance(self.citizen.profile, UserProfile)

    def test_superuser_creation(self):
        """Verify create_superuser method sets correct flags and ADMIN role."""
        admin_user = User.objects.create_superuser(
            email='admin@sociosolve.gov.in',
            password='SuperAdminPass123!',
            full_name='System Director'
        )
        self.assertTrue(admin_user.is_staff)
        self.assertTrue(admin_user.is_superuser)
        self.assertEqual(admin_user.role, User.Role.ADMIN)

    def test_email_uniqueness(self):
        """Verify that duplicate email addresses are rejected at database level."""
        with transaction.atomic():
            with self.assertRaises(IntegrityError):
                User.objects.create_user(
                    email='citizen@ruralimpact.org',
                    password='AnotherPassword123!',
                    full_name='Duplicate Person'
                )

    def test_category_and_challenge_relationship(self):
        """Verify Category and Challenge creation, slug auto-generation, and FK relation."""
        cat = Category.objects.create(name='Water Conservation', description='Groundwater recharge solutions')
        self.assertEqual(cat.slug, 'water-conservation')

        challenge = Challenge.objects.create(
            title='Rainwater Percolation in Black Cotton Soil',
            description='Excess runoff erodes topsoil while dry months face acute depletion.',
            category=cat,
            submitter=self.citizen,
            location='Amravati, Maharashtra',
            priority=Challenge.Priority.HIGH,
            status=Challenge.Status.APPROVED
        )
        self.assertTrue(challenge.slug.startswith('rainwater-percolation'))
        self.assertEqual(cat.challenges.count(), 1)
        self.assertEqual(self.citizen.submitted_challenges.first(), challenge)

    def test_challenge_adoption_request_and_duplicate_prevention(self):
        """Verify adoption request creation and unique constraint per university."""
        cat = Category.objects.create(name='Agriculture')
        challenge = Challenge.objects.create(
            title='Low-Cost Solar Drip Valve',
            description='Automated valve controller for drip lines.',
            category=cat,
            submitter=self.citizen,
            location='Nashik, Maharashtra'
        )
        uni = UniversityProfile.objects.create(
            user=self.uni_admin,
            name='Indian Institute of Technology Bombay',
            code='IITB',
            description='Premier engineering and technological research institute',
            location='Mumbai, Maharashtra',
            contact_email='contact@iitb.ac.in',
            verification_status=UniversityProfile.VerificationStatus.VERIFIED
        )

        # First adoption request
        req1 = ChallengeAdoptionRequest.objects.create(
            challenge=challenge,
            university=uni,
            submitted_by=self.uni_admin,
            proposal='Our mechanical and electrical labs will build an IoT valve prototype.'
        )
        self.assertEqual(challenge.adoption_requests.count(), 1)

        # Second request from same university on same challenge must be rejected (duplicate prevention)
        with transaction.atomic():
            with self.assertRaises((IntegrityError, ValidationError)):
                ChallengeAdoptionRequest.objects.create(
                    challenge=challenge,
                    university=uni,
                    submitted_by=self.uni_admin,
                    proposal='Duplicate proposal attempt.'
                )

    def test_university_departments_and_expertise(self):
        """Verify university departments and expertise relationships with constraints."""
        uni = UniversityProfile.objects.create(
            name='College of Engineering Pune',
            code='COEP',
            description='Autonomous engineering institute founded in 1854',
            location='Pune, Maharashtra',
            contact_email='dean@coep.ac.in'
        )
        dept = Department.objects.create(university=uni, name='Mechanical Engineering')
        exp = UniversityExpertise.objects.create(
            university=uni,
            department=dept,
            area_name='Fluid Mechanics & Drip Design'
        )
        self.assertEqual(uni.departments.count(), 1)
        self.assertEqual(uni.expertise_areas.count(), 1)

        # Duplicate department name for same university must fail
        with transaction.atomic():
            with self.assertRaises(IntegrityError):
                Department.objects.create(university=uni, name='Mechanical Engineering')

    def test_collaboration_project_team_and_milestones(self):
        """Verify Project, Team, TeamMembership and Milestone models."""
        cat = Category.objects.create(name='Healthcare')
        challenge = Challenge.objects.create(
            title='Portable Diagnostic Kit for Village Health Workers',
            description='Low-cost vital sign monitor for ASHA workers.',
            category=cat,
            submitter=self.citizen,
            location='Udaipur, Rajasthan'
        )
        uni = UniversityProfile.objects.create(
            name='All India Institute of Medical Technologies',
            location='New Delhi',
            contact_email='director@aiimt.ac.in'
        )
        project = Project.objects.create(
            title='ASHA Health Companion Device',
            challenge=challenge,
            university=uni,
            description='Engineering an integrated pulse-oximeter, ECG, and thermal camera hub.',
            start_date=datetime.date(2026, 1, 15),
            status=Project.Status.ACTIVE,
            progress_percentage=35
        )
        self.assertEqual(project.progress_percentage, 35)

        # Team and membership
        team = Team.objects.create(project=project, name='BioMed Squad 1', leader=self.student)
        membership = TeamMembership.objects.create(
            team=team,
            user=self.student,
            role_in_team='Hardware Lead',
            is_leader=True
        )
        self.assertEqual(team.memberships.count(), 1)

        # Duplicate team membership for same user on same team must fail
        with transaction.atomic():
            with self.assertRaises(IntegrityError):
                TeamMembership.objects.create(
                    team=team,
                    user=self.student,
                    role_in_team='Software Lead'
                )

        # Milestones
        m1 = Milestone.objects.create(
            project=project,
            title='Sensor Architecture Verification',
            stage_order=1,
            is_completed=True
        )
        m2 = Milestone.objects.create(
            project=project,
            title='PCB Fabrication',
            stage_order=2,
            is_completed=False
        )
        self.assertEqual(project.milestones.count(), 2)

        # Progress update
        update = ProgressUpdate.objects.create(
            project=project,
            author=self.student,
            title='First PCB Bench Test Completed',
            description='Bench test confirmed 98% telemetry accuracy over LoRa.',
            progress_percentage=40
        )
        self.assertEqual(project.progress_updates.count(), 1)

    def test_partnerships_and_sponsorships(self):
        """Verify IndustryProfile, PartnershipRequest, and Sponsorship models."""
        industry = IndustryProfile.objects.create(
            user=self.industry_user,
            company_name='Solaris Energy Corp',
            industry_sector='Clean Energy Systems',
            location='Bengaluru, Karnataka',
            contact_email='csr@solaris.com'
        )
        cat = Category.objects.create(name='Renewable Energy')
        challenge = Challenge.objects.create(
            title='Cold Storage Microgrid for Vaccine Centers',
            description='Solar battery buffer for remote dispensaries.',
            category=cat,
            submitter=self.citizen,
            location='Bastar, Chhattisgarh'
        )
        uni = UniversityProfile.objects.create(
            name='National Renewable Energy Institute',
            location='Bhopal',
            contact_email='info@nrei.ac.in'
        )
        project = Project.objects.create(
            title='Dispensary Solar Mini-Vault',
            challenge=challenge,
            university=uni,
            description='Thermal battery buffer.',
            start_date=datetime.date(2026, 2, 1)
        )

        part_req = PartnershipRequest.objects.create(
            industry=industry,
            project=project,
            partnership_type=PartnershipRequest.PartnershipType.SPONSORSHIP,
            proposed_contribution='Seed capital of ₹2,50,000 for battery cells and inverters.'
        )
        self.assertEqual(industry.partnership_requests.count(), 1)

        sponsorship = Sponsorship.objects.create(
            industry=industry,
            project=project,
            partnership_request=part_req,
            title='Battery Pack Seed Grant Cohort 2026',
            amount_committed=Decimal('250000.00'),
            currency='INR',
            contribution_details='Tranche 1 upon PCB completion; Tranche 2 upon field test.',
            status=Sponsorship.Status.COMMITTED
        )
        self.assertEqual(project.sponsorships.count(), 1)
        self.assertEqual(sponsorship.amount_committed, Decimal('250000.00'))

    def test_auth_views_registration(self):
        """Verify user registration view GET and successful POST."""
        response = self.client.get(reverse('accounts:register'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'accounts/register.html')

        post_data = {
            'full_name': 'Prof. Ananya Roy',
            'email': 'ananya.roy@nitr.ac.in',
            'phone_number': '+91 9988776655',
            'role': User.Role.FACULTY,
            'organization_name': 'NIT Rourkela',
            'password': 'StrongPassword2026!',
            'confirm_password': 'StrongPassword2026!',
        }
        post_response = self.client.post(reverse('accounts:register'), post_data)
        self.assertEqual(post_response.status_code, 302)
        new_user = User.objects.get(email='ananya.roy@nitr.ac.in')
        self.assertEqual(new_user.role, User.Role.FACULTY)
        self.assertTrue(new_user.check_password('StrongPassword2026!'))

    def test_auth_views_login_and_logout(self):
        """Verify user login with email/password and logout view."""
        fail_response = self.client.post(reverse('accounts:login'), {
            'email': 'citizen@ruralimpact.org',
            'password': 'WrongPassword!',
        })
        self.assertEqual(fail_response.status_code, 200)
        self.assertContains(fail_response, "Invalid email or password")

        success_response = self.client.post(reverse('accounts:login'), {
            'email': 'citizen@ruralimpact.org',
            'password': 'Password123#',
        })
        self.assertEqual(success_response.status_code, 302)

        logout_response = self.client.get(reverse('accounts:logout'))
        self.assertEqual(logout_response.status_code, 302)

    def test_profile_view_authenticated_and_anonymous(self):
        """Verify profile view enforces authentication and saves updates."""
        anon_response = self.client.get(reverse('accounts:profile'))
        self.assertEqual(anon_response.status_code, 302)
        self.assertIn('/accounts/login/', anon_response.url)

        self.client.login(username='citizen@ruralimpact.org', password='Password123#')
        auth_response = self.client.get(reverse('accounts:profile'))
        self.assertEqual(auth_response.status_code, 200)
        self.assertTemplateUsed(auth_response, 'accounts/profile.html')

        update_data = {
            'full_name': 'Ramesh S. Kulkarni',
            'phone_number': '+91 94231 12345',
            'organization_name': 'Gram Vikas Trust Maharashtra',
            'designation': 'Executive Field Director',
            'department_or_field': 'Agrarian Water Policy',
            'city': 'Nashik',
            'state': 'Maharashtra',
            'website_or_linkedin': 'https://gramvikas.org',
            'expertise_tags': 'Rainwater Harvesting, Check Dams, Drip Kits',
            'bio': 'Field worker dedicated to community water restoration in drought zones.'
        }
        update_response = self.client.post(reverse('accounts:profile'), update_data)
        self.assertEqual(update_response.status_code, 302)
        self.citizen.refresh_from_db()
        self.assertEqual(self.citizen.full_name, 'Ramesh S. Kulkarni')
        self.assertEqual(self.citizen.profile.city, 'Nashik')
        self.assertEqual(self.citizen.profile.designation, 'Executive Field Director')
