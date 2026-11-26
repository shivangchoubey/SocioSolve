from django.db import models
from django.conf import settings
from django.utils.text import slugify


class Project(models.Model):
    class Status(models.TextChoices):
        PLANNING = 'PLANNING', 'Planning & Scoping'
        ACTIVE = 'ACTIVE', 'Active Development'
        IN_REVIEW = 'IN_REVIEW', 'Under Field Review'
        COMPLETED = 'COMPLETED', 'Completed & Deployed'
        ON_HOLD = 'ON_HOLD', 'On Hold'

    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=280, unique=True, blank=True)
    challenge = models.OneToOneField(
        'challenges.Challenge',
        on_delete=models.PROTECT,
        related_name='project',
        help_text="The adopted societal challenge this project solves"
    )
    university = models.ForeignKey(
        'universities.UniversityProfile',
        on_delete=models.PROTECT,
        related_name='projects'
    )
    description = models.TextField(help_text="Project scope, methodology, architecture and milestones")
    faculty_mentor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='mentored_projects'
    )
    start_date = models.DateField()
    expected_completion_date = models.DateField(null=True, blank=True)
    actual_completion_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PLANNING, db_index=True)
    progress_percentage = models.PositiveIntegerField(default=0, help_text="0 to 100 percent completion")
    outcome_summary = models.TextField(blank=True, help_text="Measurable community impact and results achieved")
    featured_image = models.ImageField(upload_to='projects/images/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.title) or "project"
            unique_slug = base_slug
            counter = 1
            while Project.objects.filter(slug=unique_slug).exclude(pk=self.pk).exists():
                unique_slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = unique_slug
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.title} ({self.get_status_display()}) — {self.university.code or self.university.name}"


class Team(models.Model):
    project = models.OneToOneField(Project, on_delete=models.CASCADE, related_name='team')
    name = models.CharField(max_length=255, help_text="Team moniker e.g. Agritech Squad Alpha")
    leader = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='led_teams'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.name} (Project: {self.project.title})"


class TeamMembership(models.Model):
    class Status(models.TextChoices):
        ACTIVE = 'ACTIVE', 'Active Member'
        PENDING = 'PENDING', 'Pending Request'
        REMOVED = 'REMOVED', 'Removed / Inactive'

    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='memberships')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='team_memberships')
    role_in_team = models.CharField(max_length=120, default='Researcher / Developer')
    is_leader = models.BooleanField(default=False)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.ACTIVE)
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['team', 'user'],
                name='unique_team_user_membership'
            )
        ]

    def __str__(self):
        return f"{self.user.full_name} in {self.team.name} ({self.role_in_team})"


class Milestone(models.Model):
    DEFAULT_MILESTONES = [
        "1. Research & Literature Review",
        "2. Technical Planning & Architecture",
        "3. Hardware/Software Prototype",
        "4. Laboratory & Field Testing",
        "5. Community Implementation & Pilot",
        "6. Impact Evaluation & Handover"
    ]

    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='milestones')
    title = models.CharField(max_length=255)
    stage_order = models.PositiveSmallIntegerField(default=1)
    description = models.TextField(blank=True)
    target_date = models.DateField(null=True, blank=True)
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['stage_order', 'id']

    def __str__(self):
        status_symbol = "✓" if self.is_completed else "○"
        return f"[{status_symbol}] Stage {self.stage_order}: {self.title}"


class ProgressUpdate(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='progress_updates')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='authored_progress_updates')
    title = models.CharField(max_length=255)
    description = models.TextField(help_text="Detailed progress summary, findings, and next milestones")
    progress_percentage = models.PositiveIntegerField(help_text="Updated total progress (0-100)")
    attachment = models.FileField(upload_to='collaboration/updates/', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} ({self.progress_percentage}%) by {self.author.full_name}"
