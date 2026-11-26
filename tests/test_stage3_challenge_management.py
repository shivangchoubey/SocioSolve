from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.exceptions import ValidationError
from io import BytesIO
from PIL import Image

from challenges.models import Category, Challenge, ChallengeAttachment
from challenges.validators import generate_safe_filename, validate_document_file
from accounts.models import CustomUser

User = get_user_model()


def generate_test_image():
    """Generates a valid 100x100 RGB JPEG in memory."""
    file = BytesIO()
    image = Image.new('RGB', (100, 100), color=(168, 135, 88))
    image.save(file, 'jpeg')
    file.seek(0)
    return SimpleUploadedFile("test_photo.jpg", file.read(), content_type="image/jpeg")


class ChallengeManagementTests(TestCase):
    def setUp(self):
        self.client = Client()

        # Users
        self.citizen = User.objects.create_user(
            email='submitter@ruralvoice.org',
            password='Password123#',
            full_name='Gopal Das',
            role=User.Role.CITIZEN,
            organization_name='Kisan Panchayat'
        )
        self.other_citizen = User.objects.create_user(
            email='other@ruralvoice.org',
            password='Password123#',
            full_name='Maya Sharma',
            role=User.Role.CITIZEN
        )
        self.admin_user = User.objects.create_superuser(
            email='moderator@sociosolve.gov.in',
            password='SuperAdminPass123!',
            full_name='Platform Officer',
            role=User.Role.ADMIN
        )

        # Categories
        self.cat_agri = Category.objects.create(name='Agriculture', description='Agrarian innovation')
        self.cat_water = Category.objects.create(name='Water Conservation', description='Water harvesting')

    def test_challenge_submission_and_persistence(self):
        """Verify challenge creation via HTTP POST, automatic pending review status, and attachment persistence."""
        self.client.login(username='submitter@ruralvoice.org', password='Password123#')

        test_image = generate_test_image()
        test_doc = SimpleUploadedFile("survey.pdf", b"%PDF-1.4 test document content", content_type="application/pdf")

        post_data = {
            'title': 'Drip Emitter Clogging in Hard Groundwater',
            'category': self.cat_agri.id,
            'location': 'Akola, Maharashtra',
            'priority': Challenge.Priority.HIGH,
            'description': 'High mineral hardness causes premature clogging of low-pressure micro-drippers.',
            'expected_solution': 'Cost-effective ultrasonic or magnetic de-scaling inline adapter.',
            'required_skills': 'Hydraulics, Water Chemistry, Mechanical Prototyping',
            'image': test_image,
            'attachment': test_doc,
            'attachment_title': 'Akola Water Hardness Lab Analysis',
        }

        response = self.client.post(reverse('challenges:submit'), post_data)
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('challenges:my_challenges'))

        # Verify database record
        challenge = Challenge.objects.get(title='Drip Emitter Clogging in Hard Groundwater')
        self.assertEqual(challenge.submitter, self.citizen)
        self.assertEqual(challenge.status, Challenge.Status.PENDING_REVIEW)
        self.assertEqual(challenge.priority, Challenge.Priority.HIGH)
        self.assertTrue(challenge.image)

        # Verify attachment record
        self.assertEqual(challenge.attachments.count(), 1)
        att = challenge.attachments.first()
        self.assertEqual(att.title, 'Akola Water Hardness Lab Analysis')

    def test_challenge_submission_validation(self):
        """Verify server-side required field validation and length constraints."""
        self.client.login(username='submitter@ruralvoice.org', password='Password123#')

        # Short title (< 5 chars) and short description (< 20 chars)
        invalid_data = {
            'title': 'Bad',
            'category': self.cat_agri.id,
            'location': 'Nagpur',
            'priority': Challenge.Priority.LOW,
            'description': 'Too short',
        }
        response = self.client.post(reverse('challenges:submit'), invalid_data)
        self.assertEqual(response.status_code, 200)
        form = response.context['form']
        self.assertIn('title', form.errors)
        self.assertIn("Challenge title must be at least 5 characters long.", form.errors['title'][0])
        self.assertIn('description', form.errors)
        self.assertIn("at least 20 characters", form.errors['description'][0])

    def test_forbidden_file_upload_rejection(self):
        """Security: Executable or script files are strictly rejected."""
        self.client.login(username='submitter@ruralvoice.org', password='Password123#')

        malicious_file = SimpleUploadedFile("exploit.exe", b"MZ executable payload", content_type="application/octet-stream")
        post_data = {
            'title': 'Solar Pumping System Assessment',
            'category': self.cat_agri.id,
            'location': 'Wardha, Maharashtra',
            'priority': Challenge.Priority.MEDIUM,
            'description': 'Field evaluation of community solar pumping in drought blocks.',
            'attachment': malicious_file,
        }
        response = self.client.post(reverse('challenges:submit'), post_data)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Executable or script file extension")

    def test_public_discovery_and_filtering(self):
        """Verify search, category, location, and priority filtering on public discovery."""
        # Create 1 approved agri challenge in Nashik
        ch_agri = Challenge.objects.create(
            title='Groundwater Salinity in Nashik Vineyards',
            description='Saline water degrades soil porous structure.',
            category=self.cat_agri,
            submitter=self.citizen,
            location='Nashik, Maharashtra',
            priority=Challenge.Priority.HIGH,
            status=Challenge.Status.APPROVED
        )
        # Create 1 approved water challenge in Jaipur
        ch_water = Challenge.objects.create(
            title='Jaipur Urban Rainwater Harvesting',
            description='Rooftop runoff storage systems.',
            category=self.cat_water,
            submitter=self.citizen,
            location='Jaipur, Rajasthan',
            priority=Challenge.Priority.CRITICAL,
            status=Challenge.Status.APPROVED
        )
        # Create 1 pending challenge (should NOT appear publicly)
        ch_pending = Challenge.objects.create(
            title='Unreviewed Secret Pesticide Study',
            description='Study pending validation by department.',
            category=self.cat_agri,
            submitter=self.citizen,
            location='Pune, Maharashtra',
            status=Challenge.Status.PENDING_REVIEW
        )

        # 1. Base listing: shows only approved
        res = self.client.get(reverse('challenges:list'))
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, 'Groundwater Salinity in Nashik Vineyards')
        self.assertContains(res, 'Jaipur Urban Rainwater Harvesting')
        self.assertNotContains(res, 'Unreviewed Secret Pesticide Study')

        # 2. Category filter: only Water
        res_cat = self.client.get(reverse('challenges:list') + f'?category={self.cat_water.slug}')
        self.assertContains(res_cat, 'Jaipur Urban Rainwater Harvesting')
        self.assertNotContains(res_cat, 'Groundwater Salinity in Nashik Vineyards')

        # 3. Location filter: Nashik
        res_loc = self.client.get(reverse('challenges:list') + '?location=Nashik')
        self.assertContains(res_loc, 'Groundwater Salinity in Nashik Vineyards')
        self.assertNotContains(res_loc, 'Jaipur Urban Rainwater Harvesting')

        # 4. Search query
        res_q = self.client.get(reverse('challenges:list') + '?q=Salinity')
        self.assertContains(res_q, 'Groundwater Salinity in Nashik Vineyards')
        self.assertNotContains(res_q, 'Jaipur Urban Rainwater Harvesting')

    def test_pagination(self):
        """Verify pagination divides challenges across pages cleanly (9 per page)."""
        for i in range(12):
            Challenge.objects.create(
                title=f'Batch Challenge #{i:02d}',
                description=f'Detailed problem context for challenge numbered {i}.',
                category=self.cat_agri,
                submitter=self.citizen,
                location='Test City',
                status=Challenge.Status.APPROVED
            )

        res_p1 = self.client.get(reverse('challenges:list'))
        self.assertEqual(len(res_p1.context['challenges']), 9)
        self.assertTrue(res_p1.context['page_obj'].has_next())

        res_p2 = self.client.get(reverse('challenges:list') + '?page=2')
        self.assertEqual(len(res_p2.context['challenges']), 3)

    def test_challenge_detail_view_permissions(self):
        """Verify approved challenges are public, but pending/rejected challenges require author or admin access."""
        ch_approved = Challenge.objects.create(
            title='Public Approved Project',
            description='Visible to all visitors.',
            category=self.cat_agri,
            submitter=self.citizen,
            location='Nagpur',
            status=Challenge.Status.APPROVED
        )
        ch_pending = Challenge.objects.create(
            title='Private Pending Submission',
            description='Only visible to submitter and admin.',
            category=self.cat_agri,
            submitter=self.citizen,
            location='Nagpur',
            status=Challenge.Status.PENDING_REVIEW
        )

        # 1. Anonymous visitor
        res_pub = self.client.get(reverse('challenges:detail', kwargs={'slug': ch_approved.slug}))
        self.assertEqual(res_pub.status_code, 200)

        res_priv_anon = self.client.get(reverse('challenges:detail', kwargs={'slug': ch_pending.slug}))
        self.assertEqual(res_priv_anon.status_code, 403)

        # 2. Other citizen visitor
        self.client.login(username='other@ruralvoice.org', password='Password123#')
        res_priv_other = self.client.get(reverse('challenges:detail', kwargs={'slug': ch_pending.slug}))
        self.assertEqual(res_priv_other.status_code, 403)

        # 3. Author visitor
        self.client.login(username='submitter@ruralvoice.org', password='Password123#')
        res_priv_author = self.client.get(reverse('challenges:detail', kwargs={'slug': ch_pending.slug}))
        self.assertEqual(res_priv_author.status_code, 200)

        # 4. Admin visitor
        self.client.login(username='moderator@sociosolve.gov.in', password='SuperAdminPass123!')
        res_priv_admin = self.client.get(reverse('challenges:detail', kwargs={'slug': ch_pending.slug}))
        self.assertEqual(res_priv_admin.status_code, 200)

    def test_ownership_editing_and_deletion(self):
        """Verify author can edit/delete, but another user cannot."""
        challenge = Challenge.objects.create(
            title='Author Editable Problem',
            description='Original text describing the local issue.',
            category=self.cat_agri,
            submitter=self.citizen,
            location='Solapur',
            status=Challenge.Status.PENDING_REVIEW
        )

        # Other citizen attempt to edit -> 403
        self.client.login(username='other@ruralvoice.org', password='Password123#')
        res_edit_other = self.client.get(reverse('challenges:edit', kwargs={'slug': challenge.slug}))
        self.assertEqual(res_edit_other.status_code, 403)

        # Other citizen attempt to delete -> 403
        res_del_other = self.client.post(reverse('challenges:delete', kwargs={'slug': challenge.slug}))
        self.assertEqual(res_del_other.status_code, 403)

        # Author edit succeeds
        self.client.login(username='submitter@ruralvoice.org', password='Password123#')
        res_edit_author = self.client.post(reverse('challenges:edit', kwargs={'slug': challenge.slug}), {
            'title': 'Author Revised Title',
            'category': self.cat_agri.id,
            'location': 'Solapur, Maharashtra',
            'priority': Challenge.Priority.HIGH,
            'description': 'Updated context with more specific geological metrics.',
        })
        self.assertEqual(res_edit_author.status_code, 302)
        challenge.refresh_from_db()
        self.assertEqual(challenge.title, 'Author Revised Title')

        # Author delete succeeds
        res_del_author = self.client.post(reverse('challenges:delete', kwargs={'slug': challenge.slug}))
        self.assertEqual(res_del_author.status_code, 302)
        self.assertFalse(Challenge.objects.filter(id=challenge.id).exists())

    def test_unauthorized_status_modification_prevention(self):
        """Security: Submitter editing form cannot alter status by submitting status=APPROVED."""
        challenge = Challenge.objects.create(
            title='Status Tampering Attempt',
            description='Checking whether normal users can approve themselves.',
            category=self.cat_agri,
            submitter=self.citizen,
            location='Dhule',
            status=Challenge.Status.PENDING_REVIEW
        )

        self.client.login(username='submitter@ruralvoice.org', password='Password123#')
        # Submitter attempts to inject status='APPROVED'
        self.client.post(reverse('challenges:edit', kwargs={'slug': challenge.slug}), {
            'title': 'Status Tampering Attempt',
            'category': self.cat_agri.id,
            'location': 'Dhule',
            'priority': Challenge.Priority.MEDIUM,
            'description': 'Checking whether normal users can approve themselves.',
            'status': 'APPROVED'
        })
        challenge.refresh_from_db()
        # Status MUST remain PENDING_REVIEW
        self.assertEqual(challenge.status, Challenge.Status.PENDING_REVIEW)

    def test_administrator_approval_and_rejection_workflow(self):
        """Verify administrator review, approval, and rejection with feedback."""
        challenge = Challenge.objects.create(
            title='Waste Segregation Pilot',
            description='Community plastic sorting.',
            category=self.cat_agri,
            submitter=self.citizen,
            location='Nanded',
            status=Challenge.Status.PENDING_REVIEW
        )

        # 1. Non-admin attempt to access review queue -> 403
        self.client.login(username='submitter@ruralvoice.org', password='Password123#')
        res_non_admin = self.client.get(reverse('challenges:admin_review_list'))
        self.assertEqual(res_non_admin.status_code, 403)

        # 2. Admin logs in and reviews
        self.client.login(username='moderator@sociosolve.gov.in', password='SuperAdminPass123!')
        res_admin = self.client.get(reverse('challenges:admin_review_list'))
        self.assertEqual(res_admin.status_code, 200)

        # 3. Admin rejects with reason
        res_reject = self.client.post(reverse('challenges:admin_review_detail', kwargs={'slug': challenge.slug}), {
            'action': 'REJECT',
            'rejection_reason': 'Please attach municipal survey documentation.'
        })
        self.assertEqual(res_reject.status_code, 302)
        challenge.refresh_from_db()
        self.assertEqual(challenge.status, Challenge.Status.REJECTED)
        self.assertEqual(challenge.rejection_reason, 'Please attach municipal survey documentation.')

        # 4. Admin approves
        res_approve = self.client.post(reverse('challenges:admin_review_detail', kwargs={'slug': challenge.slug}), {
            'action': 'APPROVE',
            'rejection_reason': ''
        })
        self.assertEqual(res_approve.status_code, 302)
        challenge.refresh_from_db()
        self.assertEqual(challenge.status, Challenge.Status.APPROVED)
        self.assertEqual(challenge.rejection_reason, '')

    def test_dashboard_challenge_statistics(self):
        """Verify dashboard displays actual database challenge counts across all statuses."""
        Challenge.objects.create(title='C1', description='D1', category=self.cat_agri, submitter=self.citizen, location='L', status=Challenge.Status.PENDING_REVIEW)
        Challenge.objects.create(title='C2', description='D2', category=self.cat_agri, submitter=self.citizen, location='L', status=Challenge.Status.APPROVED)
        Challenge.objects.create(title='C3', description='D3', category=self.cat_agri, submitter=self.citizen, location='L', status=Challenge.Status.OPEN_FOR_COLLABORATION)
        Challenge.objects.create(title='C4', description='D4', category=self.cat_agri, submitter=self.citizen, location='L', status=Challenge.Status.REJECTED, rejection_reason='Incomplete info')
        Challenge.objects.create(title='C5', description='D5', category=self.cat_agri, submitter=self.citizen, location='L', status=Challenge.Status.IN_PROGRESS)
        Challenge.objects.create(title='C6', description='D6', category=self.cat_agri, submitter=self.citizen, location='L', status=Challenge.Status.COMPLETED)

        self.client.login(username='submitter@ruralvoice.org', password='Password123#')
        response = self.client.get(reverse('dashboard:home'))
        self.assertEqual(response.status_code, 200)
        stats = response.context['challenge_stats']
        self.assertEqual(stats['total'], 6)
        self.assertEqual(stats['pending'], 1)
        self.assertEqual(stats['approved'], 1)
        self.assertEqual(stats['open_for_collab'], 1)
        self.assertEqual(stats['in_progress'], 1)
        self.assertEqual(stats['completed'], 1)
        self.assertEqual(stats['rejected'], 1)

    def test_public_visibility_across_all_active_lifecycle_statuses(self):
        """
        Audit: Verify public discovery and detail access for APPROVED, OPEN_FOR_COLLABORATION,
        IN_PROGRESS, and COMPLETED, while ensuring PENDING_REVIEW and REJECTED remain private.
        """
        # Create challenges in all 6 statuses
        c_pending = Challenge.objects.create(
            title='Pending Challenge Alpha', description='Description content.',
            category=self.cat_agri, submitter=self.citizen, location='Pune',
            status=Challenge.Status.PENDING_REVIEW
        )
        c_approved = Challenge.objects.create(
            title='Approved Challenge Beta', description='Description content.',
            category=self.cat_agri, submitter=self.citizen, location='Pune',
            status=Challenge.Status.APPROVED
        )
        c_collab = Challenge.objects.create(
            title='Collab Challenge Gamma', description='Description content.',
            category=self.cat_agri, submitter=self.citizen, location='Pune',
            status=Challenge.Status.OPEN_FOR_COLLABORATION
        )
        c_progress = Challenge.objects.create(
            title='In Progress Challenge Delta', description='Description content.',
            category=self.cat_agri, submitter=self.citizen, location='Pune',
            status=Challenge.Status.IN_PROGRESS
        )
        c_completed = Challenge.objects.create(
            title='Completed Challenge Epsilon', description='Description content.',
            category=self.cat_agri, submitter=self.citizen, location='Pune',
            status=Challenge.Status.COMPLETED
        )
        c_rejected = Challenge.objects.create(
            title='Rejected Challenge Zeta', description='Description content.',
            category=self.cat_agri, submitter=self.citizen, location='Pune',
            status=Challenge.Status.REJECTED, rejection_reason='Out of scope.'
        )

        # 1. QuerySet check
        public_qs = Challenge.objects.public_visible()
        self.assertIn(c_approved, public_qs)
        self.assertIn(c_collab, public_qs)
        self.assertIn(c_progress, public_qs)
        self.assertIn(c_completed, public_qs)
        self.assertNotIn(c_pending, public_qs)
        self.assertNotIn(c_rejected, public_qs)

        # 2. Public discovery page view (unauthenticated client)
        self.client.logout()
        res_list = self.client.get(reverse('challenges:list'))
        self.assertEqual(res_list.status_code, 200)
        self.assertContains(res_list, 'Approved Challenge Beta')
        self.assertContains(res_list, 'Collab Challenge Gamma')
        self.assertContains(res_list, 'In Progress Challenge Delta')
        self.assertContains(res_list, 'Completed Challenge Epsilon')
        self.assertNotContains(res_list, 'Pending Challenge Alpha')
        self.assertNotContains(res_list, 'Rejected Challenge Zeta')

        # 3. Public detail page checks for unauthenticated client
        # Publicly visible statuses -> HTTP 200
        self.assertEqual(self.client.get(reverse('challenges:detail', kwargs={'slug': c_approved.slug})).status_code, 200)
        self.assertEqual(self.client.get(reverse('challenges:detail', kwargs={'slug': c_collab.slug})).status_code, 200)
        self.assertEqual(self.client.get(reverse('challenges:detail', kwargs={'slug': c_progress.slug})).status_code, 200)
        self.assertEqual(self.client.get(reverse('challenges:detail', kwargs={'slug': c_completed.slug})).status_code, 200)

        # Private statuses -> HTTP 403 Forbidden for unauthorized visitor
        self.assertEqual(self.client.get(reverse('challenges:detail', kwargs={'slug': c_pending.slug})).status_code, 403)
        self.assertEqual(self.client.get(reverse('challenges:detail', kwargs={'slug': c_rejected.slug})).status_code, 403)

    def test_invalid_status_transitions_rejected(self):
        """Audit: Enforces lifecycle state machine and rejects illegal direct status jumps."""
        ch = Challenge.objects.create(
            title='Lifecycle State Test Challenge', description='Testing valid and invalid transitions.',
            category=self.cat_water, submitter=self.citizen, location='Nashik',
            status=Challenge.Status.PENDING_REVIEW
        )

        # Illegal: PENDING_REVIEW -> COMPLETED directly
        ch.status = Challenge.Status.COMPLETED
        with self.assertRaises(ValidationError):
            ch.save()

        # Refresh and test illegal REJECT without reason
        ch.refresh_from_db()
        self.assertEqual(ch.status, Challenge.Status.PENDING_REVIEW)
        ch.status = Challenge.Status.REJECTED
        ch.rejection_reason = ""
        with self.assertRaises(ValidationError):
            ch.save()

        # Legal: PENDING_REVIEW -> APPROVED
        ch.refresh_from_db()
        ch.status = Challenge.Status.APPROVED
        ch.save()
        self.assertEqual(ch.status, Challenge.Status.APPROVED)

        # Legal: APPROVED -> OPEN_FOR_COLLABORATION
        ch.status = Challenge.Status.OPEN_FOR_COLLABORATION
        ch.save()
        self.assertEqual(ch.status, Challenge.Status.OPEN_FOR_COLLABORATION)

        # Legal: OPEN_FOR_COLLABORATION -> IN_PROGRESS
        ch.status = Challenge.Status.IN_PROGRESS
        ch.save()
        self.assertEqual(ch.status, Challenge.Status.IN_PROGRESS)

        # Legal: IN_PROGRESS -> COMPLETED
        ch.status = Challenge.Status.COMPLETED
        ch.save()
        self.assertEqual(ch.status, Challenge.Status.COMPLETED)

        # Illegal: COMPLETED -> PENDING_REVIEW
        ch.status = Challenge.Status.PENDING_REVIEW
        with self.assertRaises(ValidationError):
            ch.save()

    def test_safe_filename_generation_and_upload_security(self):
        """Audit: Verify filename sanitization and script upload blocking."""
        # Test safe filename generation
        malicious_input = "../../../etc/passwd;evil payload!@#.png"
        safe_name = generate_safe_filename(malicious_input, prefix='doc')
        self.assertNotIn('..', safe_name)
        self.assertNotIn('/', safe_name)
        self.assertNotIn('\\', safe_name)
        self.assertNotIn(';', safe_name)
        self.assertTrue(safe_name.endswith('.png'))

        # Test script blocking via validator
        script_file = SimpleUploadedFile("exploit.py", b"import os; os.system('calc')", content_type="text/x-python")
        with self.assertRaises(ValidationError):
            validate_document_file(script_file)

        exe_file = SimpleUploadedFile("trojan.exe", b"MZ\x90\x00BinaryExe", content_type="application/octet-stream")
        with self.assertRaises(ValidationError):
            validate_document_file(exe_file)

    def test_dashboard_feed_strictly_excludes_unapproved_challenges(self):
        """Audit: Dashboard feed strictly displays only verified/active challenges."""
        Challenge.objects.create(title='Public Featured 1', description='D', category=self.cat_agri, submitter=self.citizen, location='L', status=Challenge.Status.APPROVED)
        Challenge.objects.create(title='Public Collab 2', description='D', category=self.cat_agri, submitter=self.citizen, location='L', status=Challenge.Status.OPEN_FOR_COLLABORATION)
        Challenge.objects.create(title='Unverified Secret', description='D', category=self.cat_agri, submitter=self.citizen, location='L', status=Challenge.Status.PENDING_REVIEW)
        Challenge.objects.create(title='Rejected Spam', description='D', category=self.cat_agri, submitter=self.citizen, location='L', status=Challenge.Status.REJECTED, rejection_reason='Spam')

        self.client.login(username='submitter@ruralvoice.org', password='Password123#')
        response = self.client.get(reverse('dashboard:home'))
        self.assertEqual(response.status_code, 200)

        feed_titles = [c.title for c in response.context['recent_approved']]
        self.assertIn('Public Featured 1', feed_titles)
        self.assertIn('Public Collab 2', feed_titles)
        self.assertNotIn('Unverified Secret', feed_titles)
        self.assertNotIn('Rejected Spam', feed_titles)
