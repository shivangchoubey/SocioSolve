from django import forms
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from .models import CustomUser, UserProfile
from universities.models import UniversityProfile

# Publicly selectable roles for self-registration.
# ADMIN is strictly forbidden from self-registration.
PUBLIC_REGISTRATION_ROLES = [
    (CustomUser.Role.CITIZEN, 'Citizen / Problem Submitter'),
    (CustomUser.Role.NGO, 'NGO / Community Organization'),
    (CustomUser.Role.STUDENT, 'Student Innovator'),
    (CustomUser.Role.FACULTY, 'Faculty / Mentor (Verification Required)'),
    (CustomUser.Role.UNIVERSITY_ADMIN, 'University Administrator (Verification Required)'),
    (CustomUser.Role.INDUSTRY, 'Industry Partner (Verification Required)'),
]


class UserRegistrationForm(forms.ModelForm):
    role = forms.ChoiceField(
        choices=PUBLIC_REGISTRATION_ROLES,
        initial=CustomUser.Role.CITIZEN,
        widget=forms.Select(attrs={
            'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
        })
    )
    password = forms.CharField(
        label="Password",
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Enter strong password (min 8 chars)',
            'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
        }),
        help_text="Must contain at least 8 characters with letters and numbers."
    )
    confirm_password = forms.CharField(
        label="Confirm Password",
        widget=forms.PasswordInput(attrs={
            'placeholder': 'Re-enter your password',
            'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
        })
    )

    class Meta:
        model = CustomUser
        fields = ['full_name', 'email', 'phone_number', 'role', 'university', 'organization_name']
        widgets = {
            'full_name': forms.TextInput(attrs={
                'placeholder': 'e.g. Dr. Rajesh Sharma',
                'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
            }),
            'email': forms.EmailInput(attrs={
                'placeholder': 'name@institution.edu or name@domain.org',
                'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
            }),
            'phone_number': forms.TextInput(attrs={
                'placeholder': '+91 98765 43210',
                'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
            }),
            'university': forms.Select(attrs={
                'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
            }),
            'organization_name': forms.TextInput(attrs={
                'placeholder': 'University, NGO, or Enterprise name',
                'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['university'].queryset = UniversityProfile.objects.filter(
            verification_status=UniversityProfile.VerificationStatus.VERIFIED
        ).order_by('name')
        self.fields['university'].required = False
        self.fields['university'].empty_label = '-- Select University (for Faculty / Student) --'

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip().lower()
        if CustomUser.objects.filter(email=email).exists():
            raise ValidationError("An account with this email address already exists.")
        return email

    def clean_role(self):
        role = self.cleaned_data.get('role')
        # Security: strictly prevent self-registration as ADMIN
        if role == CustomUser.Role.ADMIN:
            raise ValidationError("Platform Administrator accounts cannot be self-registered. They must be provisioned by superusers.")
        allowed_roles = [r[0] for r in PUBLIC_REGISTRATION_ROLES]
        if role not in allowed_roles:
            raise ValidationError("The selected role is not available for public registration.")
        return role

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        confirm_password = cleaned_data.get("confirm_password")

        if password and confirm_password:
            if password != confirm_password:
                self.add_error('confirm_password', "Passwords do not match.")
            else:
                validate_password(password)
        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])
        # Ensure staff and superuser flags are permanently False for public registration
        user.is_staff = False
        user.is_superuser = False
        if commit:
            user.save()
        return user


class UserLoginForm(forms.Form):
    email = forms.EmailField(
        label="Email Address",
        widget=forms.EmailInput(attrs={
            'placeholder': 'registered.email@domain.com',
            'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
        })
    )
    password = forms.CharField(
        label="Password",
        widget=forms.PasswordInput(attrs={
            'placeholder': '••••••••',
            'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
        })
    )
    university = forms.ModelChoiceField(
        label="University (Faculty & Student)",
        queryset=UniversityProfile.objects.none(),
        required=False,
        empty_label="-- Keep Existing / Select University --",
        widget=forms.Select(attrs={
            'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
        })
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['university'].queryset = UniversityProfile.objects.filter(
            verification_status=UniversityProfile.VerificationStatus.VERIFIED
        ).order_by('name')

    def clean(self):
        cleaned_data = super().clean()
        email = cleaned_data.get('email', '').strip().lower()
        password = cleaned_data.get('password')

        if email and password:
            user = authenticate(username=email, password=password)
            if not user:
                raise ValidationError("Invalid email or password. Please verify your credentials.")
            if not user.is_active:
                raise ValidationError("This user account is currently deactivated.")
            self.user = user
        return cleaned_data


class UserProfileUpdateForm(forms.ModelForm):
    full_name = forms.CharField(
        widget=forms.TextInput(attrs={
            'class': 'w-full px-4 py-2 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-sm'
        })
    )
    phone_number = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'w-full px-4 py-2 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-sm'
        })
    )
    organization_name = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'w-full px-4 py-2 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-sm'
        })
    )
    bio = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'rows': 3,
            'class': 'w-full px-4 py-2 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-sm'
        })
    )

    class Meta:
        model = UserProfile
        # Explicit whitelist of non-privileged profile fields
        fields = ['designation', 'department_or_field', 'city', 'state', 'website_or_linkedin', 'expertise_tags']
        widgets = {
            'designation': forms.TextInput(attrs={'class': 'w-full px-4 py-2 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-sm'}),
            'department_or_field': forms.TextInput(attrs={'class': 'w-full px-4 py-2 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-sm'}),
            'city': forms.TextInput(attrs={'class': 'w-full px-4 py-2 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-sm'}),
            'state': forms.TextInput(attrs={'class': 'w-full px-4 py-2 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-sm'}),
            'website_or_linkedin': forms.URLInput(attrs={'class': 'w-full px-4 py-2 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-sm'}),
            'expertise_tags': forms.TextInput(attrs={'class': 'w-full px-4 py-2 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-sm'}),
        }
