from django.shortcuts import render
from challenges.models import Challenge, Category

def home(request):
    """
    Renders the public editorial landing page with data-driven context
    representing societal challenges, collaborative statistics, featured solutions,
    participating institutions, and industry partners.
    Ensures that only officially approved challenges are visible to the public.
    """
    # Query approved challenges from the database
    db_approved = Challenge.objects.approved().select_related('category', 'submitter')
    
    if db_approved.exists():
        challenges = []
        sizes = ['large', 'medium', 'medium', 'large', 'small', 'small']
        for idx, c in enumerate(db_approved[:6]):
            image_url = c.image.url if c.image else None
            challenges.append({
                "id": c.id,
                "slug": c.slug,
                "title": c.title,
                "category": c.category.name,
                "category_slug": c.category.slug,
                "location": c.location,
                "description": c.description,
                "priority": c.get_priority_display(),
                "status": c.get_status_display(),
                "image_url": image_url,
                "image": c.image,
                "size": sizes[idx % len(sizes)],
                "collaborators": c.submitter.organization_name or c.submitter.full_name,
            })
    else:
        # Editorial default demonstration items
        challenges = [
            {
                "id": 1,
                "title": "Solar-Assisted Drip Irrigation for Smallholder Farms",
                "category": "Agriculture",
                "category_slug": "agriculture",
                "location": "Nashik, Maharashtra",
                "description": "Smallholder farmers face unpredictable groundwater drawdown during dry months, leading to acute crop loss and diesel pump expenses.",
                "priority": "High",
                "status": "In Progress",
                "image": "images/challenges/agriculture/irrigation-monitoring.jpg",
                "size": "large",
                "collaborators": "Krishi Vigyan Kendra & VJTI Tech Team",
            },
            {
                "id": 2,
                "title": "Decentralized Tele-Diagnostics for Remote Primary Health Sub-Centres",
                "category": "Healthcare",
                "category_slug": "healthcare",
                "location": "Dungarpur, Rajasthan",
                "description": "Lack of timely diagnostics forces tribal families to travel 45km for basic clinical metrics and maternal screenings.",
                "priority": "Critical",
                "status": "Open for Collaboration",
                "image": "images/challenges/healthcare/rural-clinic.jpg",
                "size": "medium",
                "collaborators": "Seeking University Partner",
            },
            {
                "id": 3,
                "title": "Offline-First Interactive Science Modules for Multilingual Schools",
                "category": "Education",
                "category_slug": "education",
                "location": "Mayurbhanj, Odisha",
                "description": "Intermittent connectivity leaves tribal schools without access to interactive STEM visual aids and experiment simulations.",
                "priority": "Medium",
                "status": "In Progress",
                "image": "images/challenges/education/village-school.jpg",
                "size": "medium",
                "collaborators": "Utkal Regional Institute of Education",
            },
            {
                "id": 4,
                "title": "Community-Scale Microcatchment & Groundwater Recharge Pits",
                "category": "Water Conservation",
                "category_slug": "water",
                "location": "Anantapur, Andhra Pradesh",
                "description": "Acute arid spells require low-cost percolation pits engineered from local rock strata to restore shallow aquifers.",
                "priority": "High",
                "status": "Open for Collaboration",
                "image": "images/challenges/water/rainwater-harvesting.jpg",
                "size": "large",
                "collaborators": "Gram Vikas Trust",
            },
            {
                "id": 5,
                "title": "Decentralized Upcycling of Single-Use Agricultural Mulch Plastic",
                "category": "Waste Management",
                "category_slug": "waste-management",
                "location": "Sangli, Maharashtra",
                "description": "Discarded farm plastic film clogs water channels and open soil, needing localized mechanical shredders and composite binder solutions.",
                "priority": "Medium",
                "status": "In Progress",
                "image": "images/challenges/waste-management/plastic-recycling.jpg",
                "size": "small",
                "collaborators": "Maharashtra Institute of Tech",
            },
            {
                "id": 6,
                "title": "Mini-Grid Resilient Power for Village Vaccine Cold Storage",
                "category": "Energy & Rural Development",
                "category_slug": "energy",
                "location": "Mandla, Madhya Pradesh",
                "description": "Frequent power outages spoil essential temperature-sensitive vaccines in rural public health centres.",
                "priority": "Critical",
                "status": "Open for Collaboration",
                "image": "images/challenges/rural-development/solar-lighting.jpg",
                "size": "small",
                "collaborators": "Tribal Welfare Board & CleanPower Lab",
            },
        ]

    # Categories list for filter bar
    db_categories = Category.objects.all().order_by('name')
    if db_categories.exists():
        categories = ["All Categories"] + [cat.name for cat in db_categories]
    else:
        categories = [
            "All Categories",
            "Agriculture",
            "Healthcare",
            "Education",
            "Water Conservation",
            "Waste Management",
            "Rural Development",
            "Energy",
            "Environment",
        ]

    # Impact Statistics
    stats = {
        "challenges_submitted": 142,
        "participating_universities": 38,
        "industry_partners": 24,
        "completed_solutions": 19,
    }

    # Featured Solutions / Case Studies
    featured_solutions = [
        {
            "title": "Smart Soil Salinity & Automated Drip Controller",
            "category": "Agriculture & Water",
            "challenge": "Saline groundwater in coastal farms ruined 40% of seasonal brassica yields.",
            "collaboration": "Coastal Farmers Cooperative + Department of Electronics, Pune University + AgroTech Corp",
            "solution": "An ultra-low power soil conductivity sensor array coupled with an automated solar valve actuator.",
            "outcome": "32% water conservation and 18% improvement in crop yield across 45 pilot farms.",
            "image": "images/projects/project-irrigation.jpg",
            "year": "2025-2026",
        },
        {
            "title": "Portable Solar-Powered Ultrasound & ECG Backpack",
            "category": "Healthcare Accessibility",
            "challenge": "High infant mortality in isolated hilly hamlets due to delayed prenatal diagnostic screenings.",
            "collaboration": "Himachal Health Mission + Biomedical Engineering Dept, NIT Hamirpur + MedSys Solutions",
            "solution": "A ruggedized 4.2kg solar-rechargeable telemedicine backpack sending secure telemetry to district hospitals.",
            "outcome": "Over 1,840 mothers screened in 22 remote hamlets with zero maternal mortalities during pilot.",
            "image": "images/projects/project-telemedicine.jpg",
            "year": "2025",
        },
        {
            "title": "Community Aggregate Shredder & Interlocking Eco-Pavers",
            "category": "Waste Management & Sanitation",
            "challenge": "Over 15 tons of uncollected post-consumer plastic choking municipal drains every quarter.",
            "collaboration": "Swachh Ward Committee + Civil Engineering Lab, RVCE + InfraBuild Foundation",
            "solution": "Open-hardware plastic shredder and compaction press producing high-density interlocking drainage pavers.",
            "outcome": "11.2 tons of low-density plastic diverted, producing 4,200 durable walkway pavers.",
            "image": "images/projects/project-plastic.jpg",
            "year": "2025-2026",
        },
    ]

    # Demonstration Universities
    universities = [
        {"name": "Indian Institute of Science & Technology", "location": "Bengaluru", "tag": "Research Partner", "active_projects": 12},
        {"name": "National Institute of Agricultural Sciences", "location": "Hisar", "tag": "Agritech Co-op", "active_projects": 8},
        {"name": "College of Engineering & Technology", "location": "Pune", "tag": "Prototyping Hub", "active_projects": 15},
        {"name": "Regional Institute of Medical Technologies", "location": "Chandigarh", "tag": "Clinical Trials", "active_projects": 6},
        {"name": "National Institute of Design & Social Innovation", "location": "Ahmedabad", "tag": "Community Design", "active_projects": 9},
    ]

    # Demonstration Industry Partners
    industry_partners = [
        {"name": "Apex Engineering Group", "type": "Technical Mentorship & Hardware Prototyping", "sector": "Industrial Systems"},
        {"name": "Solaris Energy Solutions", "type": "Renewable Tech Grant & Component Supply", "sector": "Clean Energy"},
        {"name": "Arogya Diagnostics", "type": "Healthcare Equipment & Medical Regulatory Guidance", "sector": "MedTech"},
        {"name": "Kaveri Agro Tech", "type": "Field Testing Grounds & Agronomist Support", "sector": "Agri-Industry"},
        {"name": "BluePlanet EcoMaterials", "type": "R&D Sponsorship & Material Testing", "sector": "Sustainable Materials"},
    ]

    context = {
        "challenges": challenges,
        "categories": categories,
        "stats": stats,
        "featured_solutions": featured_solutions,
        "universities": universities,
        "industry_partners": industry_partners,
    }
    return render(request, "home.html", context)
