from django.db import models
from django.conf import settings
from django.utils.text import slugify


class UniversityProfile(models.Model):
    class VerificationStatus(models.TextChoices):
        PENDING = 'PENDING', 'Pending Verification'
        VERIFIED = 'VERIFIED', 'Verified Institution'
        REJECTED = 'REJECTED', 'Rejected'

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='university_profile',
        null=True,
        blank=True,
        help_text="Designated University Administrator user account"
    )
    name = models.CharField(max_length=255, unique=True)
    slug = models.SlugField(max_length=280, unique=True, blank=True)
    code = models.CharField(max_length=50, blank=True, help_text="Institutional acronym, e.g. IITB, COEP, PAU")
    description = models.TextField(help_text="Institutional overview, research centers, and innovation history")
    location = models.CharField(max_length=255, help_text="City, State")
    website = models.URLField(max_length=300, blank=True)
    contact_email = models.EmailField()
    contact_phone = models.CharField(max_length=30, blank=True, help_text="Institutional contact telephone")
    logo = models.ImageField(upload_to='universities/logos/', blank=True, null=True)
    verification_status = models.CharField(
        max_length=20,
        choices=VerificationStatus.choices,
        default=VerificationStatus.PENDING,
        db_index=True
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name) or "university"
            unique_slug = base_slug
            counter = 1
            while UniversityProfile.objects.filter(slug=unique_slug).exclude(pk=self.pk).exists():
                unique_slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = unique_slug
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} ({self.get_verification_status_display()})"


class Department(models.Model):
    university = models.ForeignKey(UniversityProfile, on_delete=models.CASCADE, related_name='departments')
    name = models.CharField(max_length=255, help_text="e.g. Computer Science, Agricultural Engineering, Biotechnology")
    head_of_department = models.CharField(max_length=255, blank=True)
    contact_email = models.EmailField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['university', 'name']
        constraints = [
            models.UniqueConstraint(
                fields=['university', 'name'],
                name='unique_university_department'
            )
        ]

    def __str__(self):
        return f"{self.name} — {self.university.name}"


class UniversityExpertise(models.Model):
    university = models.ForeignKey(UniversityProfile, on_delete=models.CASCADE, related_name='expertise_areas')
    department = models.ForeignKey(
        Department,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='expertise_areas'
    )
    area_name = models.CharField(max_length=255, help_text="Specific domain e.g. Solar Irrigation, Biomedical Sensors")
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['university', 'area_name']
        constraints = [
            models.UniqueConstraint(
                fields=['university', 'area_name'],
                name='unique_university_expertise'
            )
        ]

    def __str__(self):
        return f"{self.area_name} ({self.university.name})"
