from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model

from challenges.models import Category, Challenge, ChallengeAdoptionRequest
from universities.models import UniversityProfile
from collaboration.models import Project, Milestone, ProgressUpdate, TeamMembership
from partnerships.models import IndustryProfile, PartnershipRequest, Sponsorship

User = get_user_model()


class Stage5And6WorkflowTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.admin_user = User.objects.create_superuser(
            email='admin_s5@sociosolve.org',
            password='Password123#',
            full_name='Platform Admin',
            role=User.Role.ADMIN
        )
        self.uni_admin = User.objects.create_user(
            email='dean_s5@nit.edu',
            password='Password123#',
            full_name='Dean S5',
            role=User.Role.UNIVERSITY_ADMIN
        )
        self.student_user = User.objects.create_user(
            email='student_s5@nit.edu',
            password='Password123#',
            full_name='Aarav Student',
            role=User.Role.STUDENT
        )
        self.industry_user = User.objects.create_user(
            email='csr_s6@techcorp.com',
            password='Password123#',
            full_name='Meera CSR',
            role=User.Role.INDUSTRY
        )

        self.cat = Category.objects.create(name='Water', slug='water')
        self.challenge = Challenge.objects.create(
            title='Rural Aquifer Recharge Monitoring',
            description='Need low-cost piezometer telemetry for village wells.',
            category=self.cat,
            submitter=self.admin_user,
            location='Satara, Maharashtra',
            status=Challenge.Status.OPEN_FOR_COLLABORATION
        )
        self.university = UniversityProfile.objects.create(
            user=self.uni_admin,
            name='NIT Satara',
            code='NITS',
            location='Satara',
            description='Engineering institute.',
            contact_email='dean_s5@nit.edu',
            verification_status=UniversityProfile.VerificationStatus.VERIFIED
        )
        self.adoption = ChallengeAdoptionRequest.objects.create(
            challenge=self.challenge,
            university=self.university,
            submitted_by=self.uni_admin,
            proposal='We will deploy IoT ultrasonic water level sensors with solar telemetry.',
            estimated_duration_months=6,
            status=ChallengeAdoptionRequest.Status.PENDING
        )

    def test_adoption_approval_creates_project_and_transitions_to_in_progress_and_completed(self):
        # 1. Admin approves adoption -> auto-provisions Project + 6 Milestones + Challenge IN_PROGRESS
        self.client.login(username='admin_s5@sociosolve.org', password='Password123#')
        res = self.client.post(
            reverse('universities:admin_adoption_review', kwargs={'pk': self.adoption.pk}),
            {'action': 'APPROVED', 'review_notes': 'Approved for capstone execution.'}
        )
        self.assertEqual(res.status_code, 302)

        self.challenge.refresh_from_db()
        self.assertEqual(self.challenge.status, Challenge.Status.IN_PROGRESS)

        project = Project.objects.get(challenge=self.challenge)
        self.assertEqual(project.status, Project.Status.ACTIVE)
        self.assertEqual(project.milestones.count(), 6)

        # 2. University admin adds student to squad
        self.client.login(username='dean_s5@nit.edu', password='Password123#')
        res_add = self.client.post(
            reverse('collaboration:add_team_member', kwargs={'slug': project.slug}),
            {'email': 'student_s5@nit.edu', 'role_in_team': 'IoT Developer'}
        )
        self.assertEqual(res_add.status_code, 302)
        self.assertTrue(
            TeamMembership.objects.filter(team=project.team, user=self.student_user, status='ACTIVE').exists()
        )

        # 3. Student toggles a milestone and posts progress update
        self.client.login(username='student_s5@nit.edu', password='Password123#')
        first_milestone = project.milestones.first()
        res_toggle = self.client.post(
            reverse('collaboration:toggle_milestone', kwargs={'slug': project.slug, 'milestone_id': first_milestone.id})
        )
        self.assertEqual(res_toggle.status_code, 302)
        first_milestone.refresh_from_db()
        self.assertTrue(first_milestone.is_completed)

        res_upd = self.client.post(
            reverse('collaboration:add_progress_update', kwargs={'slug': project.slug}),
            {'title': 'Prototype Bench Test', 'description': 'Sensors calibrated.', 'progress_percentage': 45}
        )
        self.assertEqual(res_upd.status_code, 302)
        project.refresh_from_db()
        self.assertEqual(project.progress_percentage, 45)

        # 4. University admin marks project COMPLETED -> syncs Challenge to COMPLETED
        self.client.login(username='dean_s5@nit.edu', password='Password123#')
        res_comp = self.client.post(
            reverse('collaboration:update_status', kwargs={'slug': project.slug}),
            {'status': Project.Status.COMPLETED, 'outcome_summary': 'Deployed across 12 village wells with 98% uptime.'}
        )
        self.assertEqual(res_comp.status_code, 302)
        project.refresh_from_db()
        self.challenge.refresh_from_db()
        self.assertEqual(project.status, Project.Status.COMPLETED)
        self.assertEqual(project.progress_percentage, 100)
        self.assertEqual(self.challenge.status, Challenge.Status.COMPLETED)

    def test_industry_partnership_and_sponsorship_flow(self):
        # Create project first
        self.client.login(username='admin_s5@sociosolve.org', password='Password123#')
        self.client.post(
            reverse('universities:admin_adoption_review', kwargs={'pk': self.adoption.pk}),
            {'action': 'APPROVED', 'review_notes': 'Approved.'}
        )
        project = Project.objects.get(challenge=self.challenge)

        # Industry user creates profile and proposes sponsorship
        self.client.login(username='csr_s6@techcorp.com', password='Password123#')
        self.client.post(reverse('partnerships:profile_setup'), {
            'company_name': 'TechCorp India',
            'industry_sector': 'Clean Energy',
            'location': 'Pune',
            'website': 'https://techcorp.example.com',
            'contact_email': 'csr_s6@techcorp.com',
            'description': 'Hardware CSR program.',
            'expertise': 'Embedded IoT'
        })
        industry_profile = IndustryProfile.objects.get(user=self.industry_user)

        self.client.post(reverse('partnerships:request_create'), {
            'project': project.id,
            'partnership_type': PartnershipRequest.PartnershipType.SPONSORSHIP,
            'proposed_contribution': 'Providing 15 solar sensor kits.'
        })
        req_obj = PartnershipRequest.objects.get(industry=industry_profile)

        # Admin verifies industry & accepts partnership -> creates Sponsorship
        self.client.login(username='admin_s5@sociosolve.org', password='Password123#')
        self.client.post(reverse('partnerships:admin_verify_industry', kwargs={'pk': industry_profile.pk}), {'action': 'VERIFIED'})
        self.client.post(reverse('partnerships:admin_review_request', kwargs={'pk': req_obj.pk}), {'action': 'ACCEPTED'})

        industry_profile.refresh_from_db()
        req_obj.refresh_from_db()
        self.assertEqual(industry_profile.verification_status, IndustryProfile.VerificationStatus.VERIFIED)
        self.assertEqual(req_obj.status, PartnershipRequest.Status.ACCEPTED)
        self.assertTrue(Sponsorship.objects.filter(industry=industry_profile, project=project).exists())
