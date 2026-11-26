from django.db import models
from django.conf import settings
from django.utils.text import slugify
from django.core.exceptions import ValidationError


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    description = models.TextField(blank=True)
    icon_name = models.CharField(max_length=50, blank=True, help_text="Icon identifier for UI display")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = "Categories"
        ordering = ['name']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class ChallengeQuerySet(models.QuerySet):
    def approved(self):
        """Returns only challenges that are officially approved for public visibility or active collaboration."""
        return self.filter(
            status__in=[
                Challenge.Status.APPROVED,
                Challenge.Status.OPEN_FOR_COLLABORATION,
                Challenge.Status.IN_PROGRESS,
                Challenge.Status.COMPLETED,
            ]
        )

    def public_visible(self):
        return self.approved()


class Challenge(models.Model):
    class Priority(models.TextChoices):
        LOW = 'LOW', 'Low'
        MEDIUM = 'MEDIUM', 'Medium'
        HIGH = 'HIGH', 'High'
        CRITICAL = 'CRITICAL', 'Critical'

    class Status(models.TextChoices):
        PENDING_REVIEW = 'PENDING_REVIEW', 'Pending Review'
        APPROVED = 'APPROVED', 'Approved'
        OPEN_FOR_COLLABORATION = 'OPEN_FOR_COLLABORATION', 'Open for Collaboration'
        IN_PROGRESS = 'IN_PROGRESS', 'In Progress'
        COMPLETED = 'COMPLETED', 'Completed'
        REJECTED = 'REJECTED', 'Rejected'

    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=280, unique=True, blank=True)
    description = models.TextField(help_text="Detailed problem description and background context")
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='challenges', db_index=True)
    submitter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='submitted_challenges')
    location = models.CharField(max_length=255, help_text="e.g. Village / District, State")
    priority = models.CharField(max_length=20, choices=Priority.choices, default=Priority.MEDIUM, db_index=True)
    status = models.CharField(max_length=30, choices=Status.choices, default=Status.PENDING_REVIEW, db_index=True)
    expected_solution = models.TextField(blank=True, help_text="Desired technological or practical outcome")
    required_skills = models.CharField(max_length=255, blank=True, help_text="Comma-separated skill keywords, e.g. IoT, Agronomy, Solar")
    image = models.ImageField(upload_to='challenges/images/', blank=True, null=True)
    is_featured = models.BooleanField(default=False)
    rejection_reason = models.TextField(blank=True, help_text="Reason provided by administrator if rejected")
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = ChallengeQuerySet.as_manager()

    VALID_STATUS_TRANSITIONS = {
        Status.PENDING_REVIEW: {Status.PENDING_REVIEW, Status.APPROVED, Status.OPEN_FOR_COLLABORATION, Status.REJECTED},
        Status.APPROVED: {Status.APPROVED, Status.OPEN_FOR_COLLABORATION, Status.PENDING_REVIEW, Status.REJECTED, Status.IN_PROGRESS},
        Status.OPEN_FOR_COLLABORATION: {Status.OPEN_FOR_COLLABORATION, Status.IN_PROGRESS, Status.APPROVED, Status.REJECTED, Status.PENDING_REVIEW},
        Status.IN_PROGRESS: {Status.IN_PROGRESS, Status.COMPLETED, Status.OPEN_FOR_COLLABORATION},
        Status.COMPLETED: {Status.COMPLETED, Status.IN_PROGRESS},
        Status.REJECTED: {Status.REJECTED, Status.PENDING_REVIEW, Status.APPROVED},
    }

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status', 'priority']),
            models.Index(fields=['category', 'status']),
        ]

    @property
    def is_publicly_visible(self):
        """Returns True if the challenge is visible in public discovery and public detail views."""
        return self.status in [
            self.Status.APPROVED,
            self.Status.OPEN_FOR_COLLABORATION,
            self.Status.IN_PROGRESS,
            self.Status.COMPLETED,
        ]

    def clean(self):
        super().clean()
        if self.pk:
            orig = Challenge.objects.filter(pk=self.pk).values('status').first()
            if orig:
                orig_status = orig['status']
                if self.status != orig_status:
                    allowed = self.VALID_STATUS_TRANSITIONS.get(orig_status, {orig_status})
                    if self.status not in allowed:
                        raise ValidationError(
                            f"Invalid status transition from '{orig_status}' to '{self.status}'."
                        )
        if self.status == self.Status.REJECTED and not self.rejection_reason:
            raise ValidationError("A rejection reason is required when rejecting a challenge.")

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.title) or "challenge"
            unique_slug = base_slug
            counter = 1
            while Challenge.objects.filter(slug=unique_slug).exclude(pk=self.pk).exists():
                unique_slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = unique_slug
        self.clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.title} ({self.get_status_display()})"


class ChallengeAttachment(models.Model):
    challenge = models.ForeignKey(Challenge, on_delete=models.CASCADE, related_name='attachments')
    file = models.FileField(upload_to='challenges/documents/')
    title = models.CharField(max_length=255, blank=True)
    file_type = models.CharField(max_length=50, blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title or f"Attachment for Challenge #{self.challenge_id}"


class ChallengeAdoptionRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = 'PENDING', 'Pending Review'
        APPROVED = 'APPROVED', 'Approved'
        REJECTED = 'REJECTED', 'Rejected'
        WITHDRAWN = 'WITHDRAWN', 'Withdrawn'

    challenge = models.ForeignKey(Challenge, on_delete=models.CASCADE, related_name='adoption_requests')
    university = models.ForeignKey('universities.UniversityProfile', on_delete=models.CASCADE, related_name='adoption_requests')
    submitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='adoption_requests_submitted')
    proposal = models.TextField(help_text="Proposed technical methodology, research approach and student squad plan")
    proposed_departments = models.CharField(max_length=255, blank=True, help_text="Designated departments involved")
    relevant_expertise = models.CharField(max_length=255, blank=True, help_text="Designated domain expertise applied")
    additional_notes = models.TextField(blank=True, help_text="Equipment, facilities, or fieldwork logistics considerations")
    estimated_duration_months = models.PositiveIntegerField(default=6)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING, db_index=True)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_adoptions')
    review_notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['challenge', 'university'],
                name='unique_challenge_university_adoption'
            )
        ]

    def clean(self):
        super().clean()
        if hasattr(self, 'university') and self.university:
            from universities.models import UniversityProfile
            if self.university.verification_status != UniversityProfile.VerificationStatus.VERIFIED:
                raise ValidationError({
                    'university': "Only verified universities are permitted to submit adoption requests for challenges."
                })
        if hasattr(self, 'challenge') and self.challenge:
            if self.challenge.status in [Challenge.Status.COMPLETED, Challenge.Status.REJECTED]:
                raise ValidationError({
                    'challenge': f"Challenges in '{self.challenge.get_status_display()}' status cannot be adopted."
                })

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Adoption Request: {self.university.name} for '{self.challenge.title}' ({self.get_status_display()})"
