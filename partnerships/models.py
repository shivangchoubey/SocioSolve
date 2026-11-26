from django.db import models
from django.conf import settings
from django.utils.text import slugify


class IndustryProfile(models.Model):
    class VerificationStatus(models.TextChoices):
        PENDING = 'PENDING', 'Pending Verification'
        VERIFIED = 'VERIFIED', 'Verified Partner'
        REJECTED = 'REJECTED', 'Rejected'

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='industry_profile',
        null=True,
        blank=True,
        help_text="Designated Industry Liaison user account"
    )
    company_name = models.CharField(max_length=255, unique=True)
    slug = models.SlugField(max_length=280, unique=True, blank=True)
    description = models.TextField(help_text="Corporate overview, CSR mission, R&D labs, and social investment focus")
    industry_sector = models.CharField(max_length=150, help_text="e.g. Clean Energy, Agritech, MedTech, Heavy Systems")
    location = models.CharField(max_length=255, help_text="Headquarters city, state")
    website = models.URLField(max_length=300, blank=True)
    contact_email = models.EmailField()
    expertise = models.TextField(blank=True, help_text="Areas where company engineers can provide technical mentorship")
    company_logo = models.ImageField(upload_to='partnerships/logos/', blank=True, null=True)
    verification_status = models.CharField(
        max_length=20,
        choices=VerificationStatus.choices,
        default=VerificationStatus.PENDING,
        db_index=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['company_name']

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.company_name) or "industry"
            unique_slug = base_slug
            counter = 1
            while IndustryProfile.objects.filter(slug=unique_slug).exclude(pk=self.pk).exists():
                unique_slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = unique_slug
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.company_name} ({self.get_verification_status_display()})"


class PartnershipRequest(models.Model):
    class PartnershipType(models.TextChoices):
        MENTORSHIP = 'MENTORSHIP', 'Technical Mentorship & Advisory'
        SPONSORSHIP = 'SPONSORSHIP', 'Financial / Prototyping Sponsorship'
        TECHNICAL_RESOURCES = 'TECHNICAL_RESOURCES', 'Hardware, Tools & Cloud Resources'
        JOINT_R_AND_D = 'JOINT_R_AND_D', 'Joint Applied R&D Collaboration'

    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending Review'
        ACCEPTED = 'ACCEPTED', 'Accepted & Active'
        REJECTED = 'REJECTED', 'Declined'
        COMPLETED = 'COMPLETED', 'Fulfilled / Completed'

    industry = models.ForeignKey(IndustryProfile, on_delete=models.CASCADE, related_name='partnership_requests')
    challenge = models.ForeignKey(
        'challenges.Challenge',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='industry_requests',
        help_text="Target societal challenge (if expressing interest prior to or during adoption)"
    )
    project = models.ForeignKey(
        'collaboration.Project',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='industry_requests',
        help_text="Active university project (if sponsoring or mentoring an established squad)"
    )
    partnership_type = models.CharField(
        max_length=30,
        choices=PartnershipType.choices,
        default=PartnershipType.MENTORSHIP,
        db_index=True
    )
    proposed_contribution = models.TextField(help_text="Specific resources, hours of mentorship, or funding proposed")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_partnerships'
    )
    response_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        target = self.project.title if self.project else (self.challenge.title if self.challenge else "General Partnership")
        return f"{self.industry.company_name} - {self.get_partnership_type_display()} for '{target}'"


class Sponsorship(models.Model):
    class Status(models.TextChoices):
        PROPOSED = 'PROPOSED', 'Proposed'
        COMMITTED = 'COMMITTED', 'Formally Committed'
        DISBURSED = 'DISBURSED', 'Disbursed / Fulfilled'

    industry = models.ForeignKey(IndustryProfile, on_delete=models.CASCADE, related_name='sponsorships')
    project = models.ForeignKey('collaboration.Project', on_delete=models.CASCADE, related_name='sponsorships')
    partnership_request = models.ForeignKey(
        PartnershipRequest,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='sponsorship_records'
    )
    title = models.CharField(max_length=255, help_text="e.g. IoT Sensor Seed Grant Cohort 2026")
    amount_committed = models.DecimalField(max_digits=12, decimal_places=2, default=0.00, help_text="Committed valuation in INR")
    currency = models.CharField(max_length=10, default='INR')
    contribution_details = models.TextField(help_text="Description of financial schedule, component supplies, or cloud credits")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PROPOSED, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"₹{self.amount_committed} ({self.get_status_display()}) from {self.industry.company_name} to {self.project.title}"
