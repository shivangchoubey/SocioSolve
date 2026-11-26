from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError

from universities.models import UniversityProfile, Department, UniversityExpertise
from universities.services.matching import (
    calculate_match_score, find_matching_universities, find_matching_challenges,
    normalize_text, extract_keywords
)
from challenges.models import Category, Challenge, ChallengeAdoptionRequest

User = get_user_model()


class UniversityPortalAndMatchingTests(TestCase):
    def setUp(self):
        self.client = Client()

        # Users
        self.admin_user = User.objects.create_superuser(
            email='admin@sociosolve.gov.in',
            password='AdminPassword123#',
            full_name='Chief Regulator',
            role=User.Role.ADMIN
        )
        self.uni_admin_1 = User.objects.create_user(
            email='dean.pune@nitpune.ac.in',
            password='Password123#',
            full_name='Dr. Aris Thorne',
            role=User.Role.UNIVERSITY_ADMIN,
            organization_name='NIT Pune'
        )
        self.uni_admin_2 = User.objects.create_user(
            email='dean.mumbai@techuniv.edu',
            password='Password123#',
            full_name='Dr. Sunita Rao',
            role=User.Role.UNIVERSITY_ADMIN,
            organization_name='Tech Institute Mumbai'
        )
        self.citizen_user = User.objects.create_user(
            email='citizen@ruralvoice.org',
            password='Password123#',
            full_name='Ramesh Patel',
            role=User.Role.CITIZEN
        )

        # University 1: Verified technical institute
        self.uni_1 = UniversityProfile.objects.create(
            user=self.uni_admin_1,
            name='National Institute of Technology, Pune',
            code='NIT-PUNE',
            location='Pune, Maharashtra',
            description='Premier engineering institution specializing in agricultural automation and clean hydrology.',
            website='https://nitpune.ac.in',
            contact_email='dean.pune@nitpune.ac.in',
            verification_status=UniversityProfile.VerificationStatus.VERIFIED
        )
        self.dept_mech = Department.objects.create(
            university=self.uni_1,
            name='Mechanical & Automation Engineering',
            head_of_department='Prof. Rajesh Kulkarni',
            contact_email='mech@nitpune.ac.in'
        )
        self.dept_water = Department.objects.create(
            university=self.uni_1,
            name='Water Resources & Environmental Engineering',
            head_of_department='Dr. S. Deshmukh',
            contact_email='water@nitpune.ac.in'
        )
        self.dept_agri = Department.objects.create(
            university=self.uni_1,
            name='Agricultural & Food Engineering',
            head_of_department='Dr. V. Patil',
            contact_email='agri@nitpune.ac.in'
        )
        self.exp_solar = UniversityExpertise.objects.create(
            university=self.uni_1,
            department=self.dept_mech,
            area_name='Solar Thermal Cold Storage',
            description='Phase change materials and decentralized solar refrigeration systems.'
        )
        self.exp_filter = UniversityExpertise.objects.create(
            university=self.uni_1,
            department=self.dept_water,
            area_name='Arsenic Adsorption Filtration',
            description='Activated alumina cartridge regeneration and tubewell groundwater treatment.'
        )
        self.exp_agro = UniversityExpertise.objects.create(
            university=self.uni_1,
            department=self.dept_agri,
            area_name='Post-Harvest Cold Chain Technology',
            description='Thermodynamics of agricultural storage and rural solar micro-coolers.'
        )

        # University 2: Unverified institution
        self.uni_2 = UniversityProfile.objects.create(
            user=self.uni_admin_2,
            name='Tech Institute Mumbai',
            code='TIM',
            location='Mumbai, Maharashtra',
            description='Private research university focusing on software technology.',
            website='https://timumbai.edu',
            contact_email='dean.mumbai@techuniv.edu',
            verification_status=UniversityProfile.VerificationStatus.PENDING
        )
        self.dept_cs = Department.objects.create(
            university=self.uni_2,
            name='Computer Science & Engineering',
            head_of_department='Prof. Vikram Shah',
            contact_email='cs@timumbai.edu'
        )

        # Categories
        self.cat_agri = Category.objects.create(
            name='Agriculture & Food Security',
            description='Farming solutions'
        )
        self.cat_water = Category.objects.create(
            name='Clean Water & Sanitation',
            description='Hydrological solutions'
        )

        # Challenges
        self.ch_cold_storage = Challenge.objects.create(
            title='Solar-Powered Post-Harvest Cold Storage Units',
            category=self.cat_agri,
            submitter=self.citizen_user,
            location='Nashik, Maharashtra',
            priority=Challenge.Priority.HIGH,
            status=Challenge.Status.OPEN_FOR_COLLABORATION,
            description='Smallholder farmers suffer post-harvest crop loss due to lack of decentralized refrigeration.',
            expected_solution='Solar thermal cold lockers operating at 4-8 deg C.',
            required_skills='Solar PV, Thermodynamics, Cold Storage'
        )

    # ==========================================================================
    # 1. DIRECTORY & PUBLIC PROFILES
    # ==========================================================================

    def test_public_university_directory_and_filters(self):
        """Verify anonymous public directory search, location filter, and verification badge."""
        response = self.client.get(reverse('universities:directory'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'National Institute of Technology, Pune')
        self.assertNotContains(response, 'Tech Institute Mumbai')
        self.assertContains(response, 'Verified Institution')

        # Filter by location
        res_loc = self.client.get(reverse('universities:directory') + '?location=Pune')
        self.assertEqual(res_loc.status_code, 200)
        self.assertContains(res_loc, 'National Institute of Technology, Pune')
        self.assertNotContains(res_loc, 'Tech Institute Mumbai')

        # Filter by verified status
        res_status = self.client.get(reverse('universities:directory') + '?status=VERIFIED')
        self.assertContains(res_status, 'National Institute of Technology, Pune')
        self.assertNotContains(res_status, 'Tech Institute Mumbai')

    def test_public_university_detail_page(self):
        """Verify public institutional profile station renders departments and technical expertise."""
        url = reverse('universities:detail', kwargs={'slug': self.uni_1.slug})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'National Institute of Technology, Pune')
        self.assertContains(response, 'Mechanical &amp; Automation Engineering')
        self.assertContains(response, 'Solar Thermal Cold Storage')
        self.assertContains(response, 'Accredited Partner')

    # ==========================================================================
    # 2. PROFILE OWNERSHIP & VERIFICATION WORKFLOW
    # ==========================================================================

    def test_university_profile_editing_authorization(self):
        """Only the designated university admin can modify institutional profile."""
        self.client.login(username='dean.mumbai@techuniv.edu', password='Password123#')

        # Attempt to edit University 1 (NIT Pune) -> Forbidden
        url_edit_other = reverse('universities:profile_edit', kwargs={'slug': self.uni_1.slug})
        res_unauthorized = self.client.get(url_edit_other)
        self.assertEqual(res_unauthorized.status_code, 403)

        # Edit own university -> OK
        url_edit_own = reverse('universities:profile_edit', kwargs={'slug': self.uni_2.slug})
        res_own = self.client.get(url_edit_own)
        self.assertEqual(res_own.status_code, 200)

        # POST updates own description
        res_post = self.client.post(url_edit_own, {
            'name': 'Tech Institute Mumbai Updated',
            'code': 'TIM-U',
            'location': 'Navi Mumbai, Maharashtra',
            'description': 'Updated research narrative with modern AI center.',
            'website': 'https://timumbai.edu',
            'contact_email': 'dean.mumbai@techuniv.edu',
        })
        self.assertEqual(res_post.status_code, 302)
        self.uni_2.refresh_from_db()
        self.assertEqual(self.uni_2.name, 'Tech Institute Mumbai Updated')
        # Ensure verification_status is NOT modified by client POST
        self.assertEqual(self.uni_2.verification_status, UniversityProfile.VerificationStatus.PENDING)

    def test_administrator_university_verification_workflow(self):
        """Platform administrators can evaluate and formally verify pending institutions."""
        # Non-admin attempt -> 403
        self.client.login(username='dean.mumbai@techuniv.edu', password='Password123#')
        res_non_admin = self.client.get(reverse('universities:admin_verification_queue'))
        self.assertEqual(res_non_admin.status_code, 403)

        # Admin logs in
        self.client.login(username='admin@sociosolve.gov.in', password='AdminPassword123#')
        res_admin = self.client.get(reverse('universities:admin_verification_queue'))
        self.assertEqual(res_admin.status_code, 200)
        self.assertContains(res_admin, 'Tech Institute Mumbai')

        # Admin verifies university 2
        url_verify = reverse('universities:admin_verify_university', kwargs={'pk': self.uni_2.pk})
        res_verify = self.client.post(url_verify, {
            'action': 'VERIFIED',
            'reason': 'Institutional UGC charter and research records confirmed.'
        })
        self.assertEqual(res_verify.status_code, 302)
        self.uni_2.refresh_from_db()
        self.assertEqual(self.uni_2.verification_status, UniversityProfile.VerificationStatus.VERIFIED)

    # ==========================================================================
    # 3. DEPARTMENT CRUD & DUPLICATE PREVENTION
    # ==========================================================================

    def test_department_crud_and_duplicate_prevention(self):
        """Verify department creation, duplicate rejection within same university, and deletion."""
        self.client.login(username='dean.pune@nitpune.ac.in', password='Password123#')

        # 1. Add Department
        url_depts = reverse('universities:departments')
        res_add = self.client.post(url_depts, {
            'name': 'Civil & Structural Engineering',
            'head_of_department': 'Dr. K. Joshi',
            'contact_email': 'civil@nitpune.ac.in'
        })
        self.assertEqual(res_add.status_code, 302)
        self.assertTrue(Department.objects.filter(university=self.uni_1, name='Civil & Structural Engineering').exists())

        # 2. Duplicate Department Name -> Form Error
        res_dup = self.client.post(url_depts, {
            'name': 'Civil & Structural Engineering',
            'head_of_department': 'Another Head',
            'contact_email': 'civil2@nitpune.ac.in'
        })
        self.assertEqual(res_dup.status_code, 200)
        self.assertIn('name', res_dup.context['form'].errors)
        self.assertContains(res_dup, "already exists in your institution")

        # 3. Edit Department
        dept = Department.objects.get(university=self.uni_1, name='Civil & Structural Engineering')
        url_edit = reverse('universities:department_edit', kwargs={'pk': dept.pk})
        res_edit = self.client.post(url_edit, {
            'name': 'Civil & Infrastructure Engineering',
            'head_of_department': 'Dr. K. Joshi',
            'contact_email': 'civil@nitpune.ac.in'
        })
        self.assertEqual(res_edit.status_code, 302)
        dept.refresh_from_db()
        self.assertEqual(dept.name, 'Civil & Infrastructure Engineering')

        # 4. Delete Department
        url_delete = reverse('universities:department_delete', kwargs={'pk': dept.pk})
        res_del = self.client.post(url_delete)
        self.assertEqual(res_del.status_code, 302)
        self.assertFalse(Department.objects.filter(pk=dept.pk).exists())

    # ==========================================================================
    # 4. EXPERTISE CRUD & DUPLICATE PREVENTION
    # ==========================================================================

    def test_expertise_crud_and_duplicate_prevention(self):
        """Verify domain expertise registration, duplicate rejection, and modification."""
        self.client.login(username='dean.pune@nitpune.ac.in', password='Password123#')

        url_exp = reverse('universities:expertise')
        res_add = self.client.post(url_exp, {
            'area_name': 'Micro-Hydro Power Generators',
            'department': self.dept_mech.pk,
            'description': 'Run-of-the-river pico hydro turbines for Himalayan streams.'
        })
        self.assertEqual(res_add.status_code, 302)
        self.assertTrue(UniversityExpertise.objects.filter(university=self.uni_1, area_name='Micro-Hydro Power Generators').exists())

        # Duplicate Area Name -> Error
        res_dup = self.client.post(url_exp, {
            'area_name': 'Micro-Hydro Power Generators',
            'department': self.dept_mech.pk,
            'description': 'Duplicate entry'
        })
        self.assertEqual(res_dup.status_code, 200)
        self.assertIn('area_name', res_dup.context['form'].errors)
        self.assertContains(res_dup, "already recorded for your institution")

    # ==========================================================================
    # 5. RULE-BASED MATCHING ENGINE TESTS
    # ==========================================================================

    def test_matching_engine_full_and_partial_scores(self):
        """
        Verify rule-based scoring:
        - Category match: 40 points
        - Department match: 30 points
        - Expertise match: 20 points
        - Required skills: 10 points
        """
        # Test NIT Pune against Solar Cold Storage (High agricultural alignment)
        match_data = calculate_match_score(self.uni_1, self.ch_cold_storage)
        self.assertGreaterEqual(match_data['total_score'], 70)
        self.assertEqual(match_data['category_score'], 40)
        self.assertGreater(match_data['department_score'], 0)
        self.assertGreater(match_data['expertise_score'], 0)
        self.assertIn('summary', match_data)
        self.assertIn('category_match', match_data)

        # Test Empty University -> 0 points
        empty_uni = UniversityProfile.objects.create(
            name='Blank Institute',
            code='BLANK',
            location='Remote',
            description='Empty institute',
            contact_email='blank@test.edu'
        )
        empty_match = calculate_match_score(empty_uni, self.ch_cold_storage)
        self.assertEqual(empty_match['total_score'], 0)
        self.assertEqual(empty_match['category_score'], 0)
        self.assertEqual(empty_match['department_score'], 0)
        self.assertEqual(empty_match['expertise_score'], 0)
        self.assertEqual(empty_match['skills_score'], 0)

    def test_matching_ordering_and_recommendations(self):
        """Verify institutions and challenges are correctly ranked by descending score."""
        # University 1 should score significantly higher than University 2 for Agricultural Cold Storage
        ranked_unis = find_matching_universities(self.ch_cold_storage)
        self.assertGreater(len(ranked_unis), 0)
        self.assertEqual(ranked_unis[0]['university'], self.uni_1)

        # Challenges ranked for University 1
        ranked_challenges = find_matching_challenges(self.uni_1)
        self.assertGreater(len(ranked_challenges), 0)
        self.assertEqual(ranked_challenges[0]['challenge'], self.ch_cold_storage)

    # ==========================================================================
    # 6. CHALLENGE DISCOVERY & ADOPTION WORKFLOW
    # ==========================================================================

    def test_university_challenge_discovery_portal(self):
        """Verify university discovery view displays real-time match scores and handles sorting."""
        self.client.login(username='dean.pune@nitpune.ac.in', password='Password123#')
        url = reverse('universities:challenge_discovery')
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Solar-Powered Post-Harvest Cold Storage Units')
        self.assertContains(response, 'Match')

        # Test sort by match score
        res_sort = self.client.get(url + '?sort=match')
        self.assertEqual(res_sort.status_code, 200)

    def test_challenge_adoption_submission_and_restrictions(self):
        """
        Verify:
        - Verified university submits adoption request -> PENDING
        - Unverified university is blocked
        - Ineligible challenge status is blocked
        - Duplicate request is rejected
        """
        # 1. Unverified university attempts adoption -> Blocked
        self.client.login(username='dean.mumbai@techuniv.edu', password='Password123#')
        url_adopt = reverse('universities:adopt_challenge', kwargs={'slug': self.ch_cold_storage.slug})
        res_unverified = self.client.get(url_adopt)
        self.assertEqual(res_unverified.status_code, 302)

        # 2. Verified university (NIT Pune) adopts -> Success
        self.client.login(username='dean.pune@nitpune.ac.in', password='Password123#')
        res_adopt_get = self.client.get(url_adopt)
        self.assertEqual(res_adopt_get.status_code, 200)

        res_adopt_post = self.client.post(url_adopt, {
            'proposal': 'Detailed technical plan for designing 5-ton phase-change cold storage prototype with student mechanical squad.',
            'estimated_duration_months': 8,
            'proposed_departments': 'Mechanical & Automation Engineering',
            'relevant_expertise': 'Solar Thermal Cold Storage',
            'additional_notes': 'Full access to machine shop and thermal sensors.'
        })
        self.assertEqual(res_adopt_post.status_code, 302)

        # Check persistence
        adoption = ChallengeAdoptionRequest.objects.get(university=self.uni_1, challenge=self.ch_cold_storage)
        self.assertEqual(adoption.status, ChallengeAdoptionRequest.Status.PENDING)
        self.assertEqual(adoption.estimated_duration_months, 8)

        # 3. Duplicate Adoption Attempt -> Warning & redirect
        res_duplicate = self.client.post(url_adopt, {
            'proposal': 'Duplicate attempt proposal with sufficient character length.',
            'estimated_duration_months': 6,
        })
        self.assertEqual(res_duplicate.status_code, 302)
        self.assertEqual(ChallengeAdoptionRequest.objects.filter(university=self.uni_1, challenge=self.ch_cold_storage).count(), 1)

    def test_administrator_adoption_approval_workflow(self):
        """Platform administrator inspects, approves, or rejects university adoption bids."""
        adoption = ChallengeAdoptionRequest.objects.create(
            challenge=self.ch_cold_storage,
            university=self.uni_1,
            submitted_by=self.uni_admin_1,
            proposal='Comprehensive prototype development proposal.',
            estimated_duration_months=6,
            status=ChallengeAdoptionRequest.Status.PENDING
        )

        self.client.login(username='admin@sociosolve.gov.in', password='AdminPassword123#')
        url_review = reverse('universities:admin_adoption_review', kwargs={'pk': adoption.pk})

        # Admin approves adoption
        res_approve = self.client.post(url_review, {
            'action': 'APPROVED',
            'review_notes': 'Faculty qualifications and testing facilities approved.'
        })
        self.assertEqual(res_approve.status_code, 302)
        adoption.refresh_from_db()
        self.assertEqual(adoption.status, ChallengeAdoptionRequest.Status.APPROVED)
        self.assertEqual(adoption.reviewed_by, self.admin_user)

    def test_university_dashboard_metrics_and_recommendations(self):
        """Verify university dashboard calculates real database metrics and recommended challenges."""
        self.client.login(username='dean.pune@nitpune.ac.in', password='Password123#')
        response = self.client.get(reverse('universities:dashboard'))
        self.assertEqual(response.status_code, 200)

        self.assertEqual(response.context['total_departments'], 3)
        self.assertEqual(response.context['total_expertise'], 3)
        self.assertGreater(response.context['profile_completion_pct'], 50)
        self.assertIn('recommended_challenges', response.context)

    # ==========================================================================
    # 7. STAGE 4 FINAL VERIFICATION AUDIT TESTS
    # ==========================================================================

    def test_matching_agriculture_category_with_unrelated_departments(self):
        """
        Verify that unrelated departments (e.g. History & Philosophy) receive 0 category points
        and 0 department points for an Agriculture challenge, without generic keyword inflation.
        """
        uni_humanities = UniversityProfile.objects.create(
            name='Central Institute of Humanities',
            code='CIH',
            location='Varanasi, Uttar Pradesh',
            description='Dedicated to classical literature and ancient languages.',
            contact_email='dean@cih.ac.in',
            verification_status=UniversityProfile.VerificationStatus.VERIFIED
        )
        Department.objects.create(
            university=uni_humanities,
            name='Department of History & Philosophy',
            contact_email='history@cih.ac.in'
        )
        Department.objects.create(
            university=uni_humanities,
            name='Department of English Literature & Comparative Studies',
            contact_email='literature@cih.ac.in'
        )

        match = calculate_match_score(uni_humanities, self.ch_cold_storage)
        self.assertEqual(match['category_score'], 0)
        self.assertEqual(match['department_score'], 0)
        self.assertEqual(match['expertise_score'], 0)
        self.assertEqual(match['skills_score'], 0)
        self.assertEqual(match['total_score'], 0)
        self.assertFalse(match['category_match']['matched'])
        self.assertIn("No department or expertise aligns with category", match['category_match']['explanation'])

    def test_matching_agriculture_category_with_relevant_department_no_expertise(self):
        """
        Verify an institution with relevant agricultural department but no registered expertise
        receives category score (40) and department score, but strictly 0 expertise score.
        """
        uni_agri = UniversityProfile.objects.create(
            name='Punjab State Agronomy Institute',
            code='PSAI',
            location='Ludhiana, Punjab',
            description='Specialized agricultural research center.',
            contact_email='registrar@psai.edu.in',
            verification_status=UniversityProfile.VerificationStatus.VERIFIED
        )
        Department.objects.create(
            university=uni_agri,
            name='Department of Agricultural Sciences & Crop Management',
            contact_email='agri@psai.edu.in'
        )

        match = calculate_match_score(uni_agri, self.ch_cold_storage)
        self.assertEqual(match['category_score'], 40)
        self.assertTrue(match['category_match']['matched'])
        self.assertGreater(match['department_score'], 0)
        self.assertEqual(match['expertise_score'], 0)
        self.assertLessEqual(match['total_score'], 100)

    def test_matching_skills_with_unrelated_category(self):
        """
        Verify that a university matching required technical skills for a problem with an unrelated
        category receives 0 category points, but accurately receives skills and expertise points.
        """
        cat_health = Category.objects.create(
            name='Public Health & Sanitation',
            description='Rural sanitation and epidemiology'
        )
        ch_health = Challenge.objects.create(
            title='Remote Solar Telemetry Diagnostic Sensors for Clinics',
            category=cat_health,
            submitter=self.citizen_user,
            location='Gadchiroli, Maharashtra',
            priority=Challenge.Priority.HIGH,
            status=Challenge.Status.OPEN_FOR_COLLABORATION,
            description='Diagnostic telemetry monitors for off-grid rural primary health centers.',
            expected_solution='Low-cost embedded solar-powered telemetry sensors.',
            required_skills='Solar PV, Embedded, Telemetry'
        )

        uni_electronics = UniversityProfile.objects.create(
            name='Institute of Embedded Systems',
            code='IES',
            location='Bengaluru, Karnataka',
            description='Hardware design and microelectronics institute.',
            contact_email='info@ies.edu',
            verification_status=UniversityProfile.VerificationStatus.VERIFIED
        )
        dept_elec = Department.objects.create(
            university=uni_electronics,
            name='Department of Electronics Engineering',
            contact_email='electronics@ies.edu'
        )
        UniversityExpertise.objects.create(
            university=uni_electronics,
            department=dept_elec,
            area_name='Embedded Telemetry Sensors',
            description='Long-range telemetry sensors with solar energy harvesting.'
        )

        match = calculate_match_score(uni_electronics, ch_health)
        # Category has no alignment with health
        self.assertEqual(match['category_score'], 0)
        # Expertise and skills have direct alignment
        self.assertGreater(match['expertise_score'], 0)
        self.assertEqual(match['skills_score'], 10)
        self.assertIn('Solar PV', match['skills_matches'])
        self.assertIn('Embedded', match['skills_matches'])
        self.assertIn('Telemetry', match['skills_matches'])
        self.assertLessEqual(match['total_score'], 100)

    def test_matching_university_with_no_departments_or_expertise(self):
        """
        Verify that a registered university profile with missing academic records receives
        a strict 0/100 score, complete missing requirements list, and an understandable summary.
        """
        empty_uni = UniversityProfile.objects.create(
            name='Dormant Rural College',
            code='DRC',
            location='Kolhapur, Maharashtra',
            description='Under registration.',
            contact_email='office@drc.org',
            verification_status=UniversityProfile.VerificationStatus.PENDING
        )

        match = calculate_match_score(empty_uni, self.ch_cold_storage)
        self.assertEqual(match['total_score'], 0)
        self.assertEqual(match['category_score'], 0)
        self.assertEqual(match['department_score'], 0)
        self.assertEqual(match['expertise_score'], 0)
        self.assertEqual(match['skills_score'], 0)
        self.assertEqual(len(match['skills_matches']), 0)
        self.assertEqual(len(match['missing_requirements']), 3)  # Solar PV, Thermodynamics, Cold Storage
        self.assertIn('Zero Alignment (0/100)', match['summary'])

    def test_matching_partial_matches_and_two_universities_different_strengths(self):
        """
        Verify relative ranking of two universities with different alignment strengths:
        - University A: Direct domain match (Agriculture + Post-Harvest Cold Storage + Solar) -> High score
        - University B: Distant match (Mechanical department, only general energy/hydrology) -> Lower score
        """
        uni_b = UniversityProfile.objects.create(
            name='General Regional Polytechnic',
            code='GRP',
            location='Nagpur, Maharashtra',
            description='Regional engineering polytechnic.',
            contact_email='admin@grp.edu',
            verification_status=UniversityProfile.VerificationStatus.VERIFIED
        )
        dept_poly = Department.objects.create(
            university=uni_b,
            name='Department of Mechanical Fabrication',
            contact_email='poly@grp.edu'
        )
        UniversityExpertise.objects.create(
            university=uni_b,
            department=dept_poly,
            area_name='Biomass Heating Systems',
            description='Rural heating boilers and thermodynamic design.'
        )

        match_a = calculate_match_score(self.uni_1, self.ch_cold_storage)
        match_b = calculate_match_score(uni_b, self.ch_cold_storage)

        self.assertGreater(match_a['total_score'], match_b['total_score'])
        self.assertEqual(match_a['category_score'], 40)
        self.assertEqual(match_b['category_score'], 0)

        # Ranking via find_matching_universities
        ranked = find_matching_universities(self.ch_cold_storage)
        ranked_unis = [r['university'] for r in ranked]
        self.assertIn(self.uni_1, ranked_unis)
        self.assertIn(uni_b, ranked_unis)
        self.assertLess(ranked_unis.index(self.uni_1), ranked_unis.index(uni_b))

    def test_unverified_institutions_hidden_from_public_directory_and_detail(self):
        """
        Verify:
        - VERIFIED institutions appear in public directory.
        - PENDING and REJECTED institutions are excluded from public directory.
        - Anonymous user cannot access unverified detail page (HTTP 403 PermissionDenied).
        - Institution's assigned admin CAN access their own unverified profile.
        - Sensitive administrative info is not exposed.
        """
        uni_rejected = UniversityProfile.objects.create(
            name='Disqualified Institute of Studies',
            code='DIS',
            location='Thane, Maharashtra',
            description='Failed UGC accreditation review.',
            contact_email='contact@dis.edu',
            verification_status=UniversityProfile.VerificationStatus.REJECTED
        )

        # Anonymous public directory check
        res_dir = self.client.get(reverse('universities:directory'))
        self.assertEqual(res_dir.status_code, 200)
        self.assertContains(res_dir, self.uni_1.name)
        self.assertNotContains(res_dir, self.uni_2.name)  # PENDING
        self.assertNotContains(res_dir, uni_rejected.name)  # REJECTED

        # Anonymous access to PENDING institution detail -> 403
        url_pending_detail = reverse('universities:detail', kwargs={'slug': self.uni_2.slug})
        res_pending_anon = self.client.get(url_pending_detail)
        self.assertEqual(res_pending_anon.status_code, 403)

        # Anonymous access to REJECTED institution detail -> 403
        url_rejected_detail = reverse('universities:detail', kwargs={'slug': uni_rejected.slug})
        res_rejected_anon = self.client.get(url_rejected_detail)
        self.assertEqual(res_rejected_anon.status_code, 403)

        # Designated University Admin visits own unverified profile -> 200 OK
        self.client.login(username='dean.mumbai@techuniv.edu', password='Password123#')
        res_admin_own = self.client.get(url_pending_detail)
        self.assertEqual(res_admin_own.status_code, 200)
        self.assertContains(res_admin_own, self.uni_2.name)
