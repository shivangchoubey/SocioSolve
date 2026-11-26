from django import forms
from django.db import models
from django.core.exceptions import ValidationError

from .models import UniversityProfile, Department, UniversityExpertise
from challenges.models import ChallengeAdoptionRequest


class UniversityProfileForm(forms.ModelForm):
    class Meta:
        model = UniversityProfile
        fields = [
            'name', 'code', 'description', 'location',
            'website', 'contact_email', 'contact_phone', 'logo'
        ]
        widgets = {
            'name': forms.TextInput(attrs={
                'placeholder': 'e.g. National Institute of Technology, Pune',
                'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
            }),
            'code': forms.TextInput(attrs={
                'placeholder': 'e.g. NIT-PUNE, IIT-B',
                'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
            }),
            'description': forms.Textarea(attrs={
                'rows': 4,
                'placeholder': 'Institutional history, research infrastructure, centers of excellence...',
                'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
            }),
            'location': forms.TextInput(attrs={
                'placeholder': 'e.g. Pune, Maharashtra',
                'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
            }),
            'website': forms.URLInput(attrs={
                'placeholder': 'https://www.institution.edu.in',
                'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
            }),
            'contact_email': forms.EmailInput(attrs={
                'placeholder': 'dean.research@institution.edu.in',
                'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
            }),
            'contact_phone': forms.TextInput(attrs={
                'placeholder': '+91 20 2550 7000',
                'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
            }),
            'logo': forms.FileInput(attrs={
                'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
            }),
        }

    def clean_name(self):
        name = self.cleaned_data.get('name', '').strip()
        if len(name) < 3:
            raise ValidationError("Institution name must contain at least 3 characters.")
        # Check uniqueness excluding current instance
        qs = UniversityProfile.objects.filter(name__iexact=name)
        if self.instance and self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        if qs.exists():
            raise ValidationError(f"A university named '{name}' is already registered.")
        return name


class DepartmentForm(forms.ModelForm):
    class Meta:
        model = Department
        fields = ['name', 'head_of_department', 'contact_email']
        widgets = {
            'name': forms.TextInput(attrs={
                'placeholder': 'e.g. Mechanical & Automation Engineering',
                'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
            }),
            'head_of_department': forms.TextInput(attrs={
                'placeholder': 'e.g. Prof. Rajesh Kulkarni, Ph.D.',
                'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
            }),
            'contact_email': forms.EmailInput(attrs={
                'placeholder': 'mech.head@institution.edu.in',
                'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
            }),
        }

    def __init__(self, *args, **kwargs):
        self.university = kwargs.pop('university', None)
        super().__init__(*args, **kwargs)

    def clean_name(self):
        name = self.cleaned_data.get('name', '').strip()
        if len(name) < 2:
            raise ValidationError("Department name must be at least 2 characters long.")
        uni = self.university or getattr(self.instance, 'university', None)
        if uni:
            qs = Department.objects.filter(university=uni, name__iexact=name)
            if self.instance and self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise ValidationError(f"Department '{name}' already exists in your institution.")
        return name


class UniversityExpertiseForm(forms.ModelForm):
    class Meta:
        model = UniversityExpertise
        fields = ['area_name', 'department', 'description']
        widgets = {
            'area_name': forms.TextInput(attrs={
                'placeholder': 'e.g. Decentralized Solar Irrigation, Micro-Hydro Systems',
                'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
            }),
            'department': forms.Select(attrs={
                'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
            }),
            'description': forms.Textarea(attrs={
                'rows': 3,
                'placeholder': 'Specific patents, laboratory testing capabilities, test rigs, and faculty specialization...',
                'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
            }),
        }

    def __init__(self, *args, **kwargs):
        self.university = kwargs.pop('university', None)
        super().__init__(*args, **kwargs)
        uni = self.university or getattr(self.instance, 'university', None)
        if uni:
            self.fields['department'].queryset = uni.departments.all()
            self.fields['department'].required = False

    def clean_area_name(self):
        area_name = self.cleaned_data.get('area_name', '').strip()
        if len(area_name) < 2:
            raise ValidationError("Expertise domain name must be at least 2 characters long.")
        uni = self.university or getattr(self.instance, 'university', None)
        if uni:
            qs = UniversityExpertise.objects.filter(university=uni, area_name__iexact=area_name)
            if self.instance and self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise ValidationError(f"Expertise area '{area_name}' is already recorded for your institution.")
        return area_name


class ChallengeAdoptionRequestForm(forms.ModelForm):
    class Meta:
        model = ChallengeAdoptionRequest
        fields = [
            'proposal', 'estimated_duration_months',
            'proposed_departments', 'relevant_expertise', 'additional_notes'
        ]
        widgets = {
            'proposal': forms.Textarea(attrs={
                'rows': 5,
                'placeholder': 'Detailed engineering and field implementation proposal: methodology, student squad composition, research hypothesis, milestones, and community deliverables...',
                'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
            }),
            'estimated_duration_months': forms.NumberInput(attrs={
                'min': 1, 'max': 36,
                'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
            }),
            'proposed_departments': forms.TextInput(attrs={
                'placeholder': 'e.g. Mechanical Engineering, Water Resources Center',
                'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
            }),
            'relevant_expertise': forms.TextInput(attrs={
                'placeholder': 'e.g. Decentralized Solar Irrigation, IoT Water Sensors',
                'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
            }),
            'additional_notes': forms.Textarea(attrs={
                'rows': 3,
                'placeholder': 'Equipment availability, field vehicle access, faculty mentor bio...',
                'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
            }),
        }

    def clean_proposal(self):
        proposal = self.cleaned_data.get('proposal', '').strip()
        if len(proposal) < 30:
            raise ValidationError("Please provide a comprehensive adoption proposal (minimum 30 characters).")
        return proposal


class AdoptionReviewForm(forms.Form):
    class Action(models.TextChoices):
        APPROVE = 'APPROVED', 'Approve Adoption Request'
        REJECT = 'REJECTED', 'Reject Adoption Request'

    action = forms.ChoiceField(
        choices=Action.choices,
        widget=forms.RadioSelect(attrs={'class': 'mr-2 text-bronze focus:ring-bronze'})
    )
    review_notes = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'rows': 3,
            'placeholder': 'Feedback or directives for the university research team...',
            'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
        })
    )

    def clean(self):
        cleaned_data = super().clean()
        action = cleaned_data.get('action')
        notes = cleaned_data.get('review_notes', '').strip()
        if action == self.Action.REJECT and not notes:
            self.add_error('review_notes', "Please provide clear review notes explaining why this adoption request is being rejected.")
        return cleaned_data


class UniversityVerificationForm(forms.Form):
    class Action(models.TextChoices):
        VERIFY = 'VERIFIED', 'Verify Institution'
        REJECT = 'REJECTED', 'Reject Verification'

    action = forms.ChoiceField(
        choices=Action.choices,
        widget=forms.RadioSelect(attrs={'class': 'mr-2 text-bronze focus:ring-bronze'})
    )
    reason = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'rows': 2,
            'placeholder': 'Accreditation verification notes or rejection justification...',
            'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
        })
    )
