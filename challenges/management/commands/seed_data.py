from django.core.management.base import BaseCommand
from django.utils.text import slugify
from accounts.models import CustomUser, UserProfile
from challenges.models import Category, Challenge
from universities.models import UniversityProfile, Department
from partnerships.models import IndustryProfile


class Command(BaseCommand):
    help = "Seeds initial database records (categories, admin user, sample universities and challenges) for GUI browsing"

    def handle(self, *args, **options):
        self.stdout.write("Seeding SocioSolve database...")

        # 1. Categories
        categories_data = [
            ("Agriculture & Food Security", "Innovative agro-tech, soil health restoration, and sustainable yield optimization for rural smallholders.", "sprout"),
            ("Healthcare & Sanitation", "Community medical diagnostic access, maternal health tracking, and epidemiological intervention tools.", "heart-pulse"),
            ("Clean Water & Sanitation", "Decentralized water filtration, aquifer recharge monitoring, and rural greywater treatment solutions.", "droplet"),
            ("Sustainable Energy", "Off-grid micro-hydro systems, solar cold storage chains, and community biomass energy generation.", "zap"),
            ("Education & Digital Literacy", "Offline digital learning portals, vernacular educational software, and technical skill hubs.", "book-open"),
            ("Waste Management & Circular Economy", "Municipal plastic recovery networks, agricultural residue composting, and circular e-waste reclamation.", "recycle"),
            ("Rural Infrastructure", "Resilient bridge designs, flood-resistant roadways, and decentralized cold-storage supply warehouses.", "hammer"),
        ]

        created_categories = {}
        for name, desc, icon in categories_data:
            cat, created = Category.objects.get_or_create(
                slug=slugify(name),
                defaults={'name': name, 'description': desc, 'icon_name': icon}
            )
            created_categories[name] = cat
            if created:
                self.stdout.write(self.style.SUCCESS(f"  [+] Created Category: {name}"))

        # 2. Administrator Superuser
        admin_email = "admin@sociosolve.org"
        admin_pass = "AdminPassword123#"
        admin_user = CustomUser.objects.filter(email=admin_email).first()
        if not admin_user:
            admin_user = CustomUser.objects.create_superuser(
                email=admin_email,
                password=admin_pass,
                full_name="Platform Administrator",
                role=CustomUser.Role.ADMIN,
                organization_name="SocioSolve Foundation"
            )
            UserProfile.objects.get_or_create(
                user=admin_user,
                defaults={
                    'designation': 'Chief Platform Administrator',
                    'department_or_field': 'Operations & Governance',
                    'city': 'Bengaluru',
                    'state': 'Karnataka',
                    'is_verified': True
                }
            )
            self.stdout.write(self.style.SUCCESS(f"  [+] Created Administrator: {admin_email} (Password: {admin_pass})"))
        else:
            self.stdout.write(f"  [.] Administrator {admin_email} already exists.")

        # 3. Sample Citizen Contributor
        citizen_email = "citizen@ruralvoice.org"
        citizen_user = CustomUser.objects.filter(email=citizen_email).first()
        if not citizen_user:
            citizen_user = CustomUser.objects.create_user(
                email=citizen_email,
                password="Password123#",
                full_name="Ramesh Patel",
                role=CustomUser.Role.CITIZEN,
                organization_name="Kisan Kalyan Union"
            )
            UserProfile.objects.get_or_create(
                user=citizen_user,
                defaults={
                    'designation': 'Community Organizer',
                    'department_or_field': 'Rural Development',
                    'city': 'Nashik',
                    'state': 'Maharashtra',
                    'is_verified': True
                }
            )
            self.stdout.write(self.style.SUCCESS(f"  [+] Created Citizen User: {citizen_email}"))

        # 4. Sample University Admin
        uni_email = "dean@techuniv.edu"
        uni_user = CustomUser.objects.filter(email=uni_email).first()
        if not uni_user:
            uni_user = CustomUser.objects.create_user(
                email=uni_email,
                password="Password123#",
                full_name="Dr. Aris Thorne",
                role=CustomUser.Role.UNIVERSITY_ADMIN,
                organization_name="National Institute of Technology"
            )
            UserProfile.objects.get_or_create(
                user=uni_user,
                defaults={
                    'designation': 'Dean of Innovation & Research',
                    'department_or_field': 'Mechanical & Environmental Engineering',
                    'city': 'Pune',
                    'state': 'Maharashtra',
                    'is_verified': True
                }
            )
            self.stdout.write(self.style.SUCCESS(f"  [+] Created University User: {uni_email}"))

        # 5. University Profile
        uni_profile, u_created = UniversityProfile.objects.get_or_create(
            code="NIT-PUNE",
            defaults={
                'name': 'National Institute of Technology, Pune',
                'user': uni_user,
                'slug': 'national-institute-of-technology-pune',
                'location': 'Pune, Maharashtra',
                'website': 'https://nitpune.ac.in',
                'contact_email': uni_email,
                'verification_status': UniversityProfile.VerificationStatus.VERIFIED,
                'description': 'Premier technological institute focusing on applied societal robotics, agro-machinery, and clean hydrology.'
            }
        )
        if u_created:
            Department.objects.get_or_create(
                university=uni_profile,
                name="Mechanical & Automation Engineering",
                defaults={'head_of_department': 'Prof. Rajesh Kulkarni', 'contact_email': 'mech@nitpune.ac.in'}
            )
            Department.objects.get_or_create(
                university=uni_profile,
                name="Water Resource & Environmental Sciences",
                defaults={'head_of_department': 'Dr. Sunita Deshmukh', 'contact_email': 'water@nitpune.ac.in'}
            )
            self.stdout.write(self.style.SUCCESS(f"  [+] Created University Profile: {uni_profile.name}"))

        # 6. Sample Challenges across different statuses
        sample_challenges = [
            {
                'title': "Solar-Powered Post-Harvest Cold Storage Units for Smallholder Farmers",
                'category': created_categories["Agriculture & Food Security"],
                'submitter': citizen_user,
                'location': "Nashik, Maharashtra",
                'priority': Challenge.Priority.HIGH,
                'status': Challenge.Status.APPROVED,
                'description': "Over 35% of harvested perishable crops in the Niphad block suffer from rapid spoil within 72 hours due to an erratic 3-phase grid supply and lack of decentralized refrigeration. Smallholder farmers are forced into distress selling at 60% below market value during harvest peaks.",
                'expected_solution': "A modular, decentralized 5-metric-ton solar-thermal or battery-buffered cold locker operating at 4-8 deg C using Phase Change Materials (PCM) to sustain temperature through 18 hours of intermittent solar input.",
                'required_skills': "Thermodynamics, Solar PV System Design, IoT Temperature Telemetry, Local Cold Chain Logistics",
                'is_featured': True
            },
            {
                'title': "Fluoride and Arsenic Decentralized Adsorption Filtration in Rural Tubewells",
                'category': created_categories["Clean Water & Sanitation"],
                'submitter': citizen_user,
                'location': "Dhar, Madhya Pradesh",
                'priority': Challenge.Priority.CRITICAL,
                'status': Challenge.Status.OPEN_FOR_COLLABORATION,
                'description': "Groundwater in 14 villages in the Dhar tribal belt exhibits fluoride concentrations exceeding 4.2 mg/L and trace arsenic, resulting in rampant skeletal fluorosis and dental calcification among primary school children.",
                'expected_solution': "Community-scale, low-maintenance activated alumina or indigenous biochar-based adsorption filtration cartridges that can be regenerated on-site without hazardous chemical handling.",
                'required_skills': "Chemical Engineering, Hydrogeology, Water Quality Testing, Community Operations",
                'is_featured': True
            },
            {
                'title': "Offline Digital STEM Learning Lab for Remote Primary Classrooms",
                'category': created_categories["Education & Digital Literacy"],
                'submitter': citizen_user,
                'location': "Koraput, Odisha",
                'priority': Challenge.Priority.MEDIUM,
                'status': Challenge.Status.PENDING_REVIEW,
                'description': "High-altitude primary schools lack cellular connectivity and power reliability, leaving 1,200 students without access to standardized interactive STEM simulations and vernacular pedagogical resources.",
                'expected_solution': "Low-power Raspberry Pi single-board computers acting as localized Wi-Fi hotspot servers pre-loaded with Kolibri and vernacular interactive math/science modules, powered by a 20W mini-solar panel.",
                'required_skills': "Embedded Linux, Educational Technology, Vernacular Content Adaptation, Low-Power Electronics",
                'is_featured': False
            }
        ]

        for c_data in sample_challenges:
            c_slug = slugify(c_data['title'])
            chal, c_created = Challenge.objects.get_or_create(
                slug=c_slug,
                defaults=c_data
            )
            if c_created:
                self.stdout.write(self.style.SUCCESS(f"  [+] Created Challenge: {chal.title} ({chal.status})"))

        self.stdout.write(self.style.SUCCESS("\nSocioSolve seed completed successfully!"))
