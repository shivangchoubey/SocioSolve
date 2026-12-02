from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver


class CustomUserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError('The Email field must be set')
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('role', CustomUser.Role.ADMIN)

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superuser must have is_staff=True.')
        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superuser must have is_superuser=True.')

        return self.create_user(email, password, **extra_fields)


class CustomUser(AbstractUser):
    class Role(models.TextChoices):
        CITIZEN = 'CITIZEN', 'Citizen / Problem Submitter'
        NGO = 'NGO', 'NGO / Organization'
        UNIVERSITY_ADMIN = 'UNIVERSITY_ADMIN', 'University Administrator'
        STUDENT = 'STUDENT', 'Student'
        FACULTY = 'FACULTY', 'Faculty / Mentor'
        INDUSTRY = 'INDUSTRY', 'Industry Partner'
        ADMIN = 'ADMIN', 'Platform Administrator'

    username = models.CharField(max_length=150, unique=True, blank=True, null=True)
    email = models.EmailField(unique=True)
    full_name = models.CharField(max_length=255)
    phone_number = models.CharField(max_length=20, blank=True, null=True)
    role = models.CharField(max_length=30, choices=Role.choices, default=Role.CITIZEN)
    organization_name = models.CharField(max_length=255, blank=True, null=True)
    university = models.ForeignKey(
        'universities.UniversityProfile',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='affiliated_users',
        help_text="Affiliated university for Faculty and Student accounts"
    )
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    bio = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = CustomUserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['full_name']

    def __str__(self):
        return f"{self.full_name} ({self.email}) - {self.get_role_display()}"


class UserProfile(models.Model):
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE, related_name='profile')
    designation = models.CharField(max_length=150, blank=True, help_text="e.g. Lead Researcher, Field Officer, Professor")
    department_or_field = models.CharField(max_length=150, blank=True, help_text="e.g. Mechanical Engineering, Agronomy")
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    website_or_linkedin = models.URLField(max_length=300, blank=True)
    expertise_tags = models.CharField(max_length=255, blank=True, help_text="Comma-separated skills/expertise tags")
    is_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Profile of {self.user.full_name} ({self.user.email})"


@receiver(post_save, sender=CustomUser)
def create_or_update_user_profile(sender, instance, created, **kwargs):
    if created:
        UserProfile.objects.create(user=instance)
    else:
        if hasattr(instance, 'profile'):
            instance.profile.save()
