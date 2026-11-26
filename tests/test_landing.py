from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model

User = get_user_model()

class LandingPageTests(TestCase):
    def setUp(self):
        self.client = Client()

    def test_home_page_status_and_template(self):
        """Verify that home page loads with 200 OK and uses correct template."""
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'home.html')
        self.assertTemplateUsed(response, 'base.html')
        self.assertTemplateUsed(response, 'includes/navbar.html')
        self.assertTemplateUsed(response, 'includes/footer.html')

    def test_official_palette_and_typography_present(self):
        """Verify that official 5-color palette and Google Fonts are referenced."""
        response = self.client.get(reverse('home'))
        content = response.content.decode('utf-8')
        
        # Typography: DM Serif Display & DM Sans
        self.assertIn('family=DM+Sans', content)
        self.assertIn('family=DM+Serif+Display', content)
        
        # Color classes or design elements: espresso, ivory, stone, bronze, charcoal
        self.assertIn('bg-espresso', content)
        self.assertIn('bg-ivory', content)
        self.assertIn('text-bronze', content)
        self.assertIn('text-charcoal', content)

    def test_editorial_sections_present(self):
        """Verify that all required editorial sections from Part 5 are present."""
        response = self.client.get(reverse('home'))
        content = response.content.decode('utf-8')

        # Hero section headline and copy
        self.assertIn('Collective thinking.', content)
        self.assertIn('Meaningful change.', content)
        self.assertIn('Connecting communities, universities and industries', content)
        self.assertIn('Explore Challenges', content)
        self.assertIn('Submit a Challenge', content)

        # Section 1: Our Purpose
        self.assertIn('Every meaningful solution begins with understanding the problem.', content)

        # Section 2: Discover Societal Challenges
        self.assertIn('Problems worth solving.', content)
        self.assertIn('Curated Submissions', content)

        # Section 3: How Collaboration Works
        self.assertIn('Different perspectives. One shared purpose.', content)
        self.assertIn('Communities & NGOs', content)
        self.assertIn('Universities & Students', content)
        self.assertIn('Industry & Mentors', content)

        # Section 4: Impact Statistics
        self.assertIn('Challenges Submitted', content)
        self.assertIn('Universities Enrolled', content)
        self.assertIn('Industry Partners', content)
        self.assertIn('Deployed Solutions', content)

        # Section 5: Featured Solutions
        self.assertIn('From challenges to change.', content)

        # Section 6: University Network
        self.assertIn('University Innovation Network.', content)

        # Section 7: Industry Partnerships
        self.assertIn('Industry expertise meets grassroots purpose.', content)

        # Section 8: Final CTA
        self.assertIn('Be part of the solution.', content)

    def test_navigation_and_cta_links(self):
        """Verify that all CTA buttons and portal links point to valid views instead of dummy anchors."""
        response = self.client.get(reverse('home'))
        content = response.content.decode('utf-8')

        # Hero Submit Link
        self.assertIn(reverse('challenges:submit'), content)

        # Challenge Grid 'View All Approved Challenges'
        self.assertIn(reverse('challenges:list'), content)

        # University Network 'Institutional Portal ↗'
        self.assertIn(reverse('universities:dashboard'), content)

        # Section 8 CTA Tripartite Cards
        self.assertIn(reverse('challenges:submit'), content)
        self.assertIn(reverse('universities:directory'), content)
        self.assertIn(reverse('accounts:register'), content)

    def test_custom_user_model(self):
        """Verify CustomUser role choices and email unique constraint."""
        self.assertEqual(User.USERNAME_FIELD, 'email')
        roles = [r[0] for r in User.Role.choices]
        self.assertIn('CITIZEN', roles)
        self.assertIn('NGO', roles)
        self.assertIn('UNIVERSITY_ADMIN', roles)
        self.assertIn('STUDENT', roles)
        self.assertIn('FACULTY', roles)
        self.assertIn('INDUSTRY', roles)
        self.assertIn('ADMIN', roles)
