from django import forms
from django.db import models
from django.core.exceptions import ValidationError
from .models import Challenge, ChallengeAttachment, Category
from .validators import validate_image_file, validate_document_file


class ChallengeSubmissionForm(forms.ModelForm):
    image = forms.ImageField(
        required=False,
        validators=[validate_image_file],
        widget=forms.FileInput(attrs={
            'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
        }),
        help_text="Upload high-resolution documentary photograph (JPG, PNG, WebP up to 5MB)."
    )
    attachment = forms.FileField(
        required=False,
        validators=[validate_document_file],
        widget=forms.FileInput(attrs={
            'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
        }),
        help_text="Optional technical document, survey, or data sheet (PDF, Word, CSV up to 10MB)."
    )
    attachment_title = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'placeholder': 'Document title (e.g. Soil Salinity Survey Report 2026)',
            'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
        })
    )

    class Meta:
        model = Challenge
        # Excludes status, submitter, slug, rejection_reason, is_featured from client tampering
        fields = [
            'title',
            'category',
            'location',
            'priority',
            'description',
            'expected_solution',
            'required_skills',
            'image',
        ]
        widgets = {
            'title': forms.TextInput(attrs={
                'placeholder': 'e.g. Solar-Powered Groundwater Recharge in Arid Zone',
                'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
            }),
            'category': forms.Select(attrs={
                'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
            }),
            'location': forms.TextInput(attrs={
                'placeholder': 'e.g. Village Sangli, Maharashtra',
                'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
            }),
            'priority': forms.Select(attrs={
                'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
            }),
            'description': forms.Textarea(attrs={
                'rows': 5,
                'placeholder': 'Provide comprehensive context: who is affected, field observations, historical attempts, and environmental constraints...',
                'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
            }),
            'expected_solution': forms.Textarea(attrs={
                'rows': 3,
                'placeholder': 'What would a practical, affordable, and durable solution look like in this community?',
                'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
            }),
            'required_skills': forms.TextInput(attrs={
                'placeholder': 'Comma-separated skill keywords, e.g. Agronomy, Embedded IoT, Hydraulic Engineering',
                'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
            }),
        }

    def clean_title(self):
        title = self.cleaned_data.get('title', '').strip()
        if len(title) < 5:
            raise ValidationError("Challenge title must be at least 5 characters long.")
        return title

    def clean_description(self):
        description = self.cleaned_data.get('description', '').strip()
        if len(description) < 20:
            raise ValidationError("Please provide a more detailed problem description (at least 20 characters).")
        return description


class ChallengeUpdateForm(forms.ModelForm):
    image = forms.ImageField(
        required=False,
        validators=[validate_image_file],
        widget=forms.FileInput(attrs={
            'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
        })
    )

    class Meta:
        model = Challenge
        # Users cannot alter status or submitter via edit form
        fields = [
            'title',
            'category',
            'location',
            'priority',
            'description',
            'expected_solution',
            'required_skills',
            'image',
        ]
        widgets = {
            'title': forms.TextInput(attrs={'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'}),
            'category': forms.Select(attrs={'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'}),
            'location': forms.TextInput(attrs={'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'}),
            'priority': forms.Select(attrs={'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'}),
            'description': forms.Textarea(attrs={'rows': 5, 'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'}),
            'expected_solution': forms.Textarea(attrs={'rows': 3, 'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'}),
            'required_skills': forms.TextInput(attrs={'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'}),
        }


class ChallengeAdminReviewForm(forms.Form):
    class Action(models.TextChoices):
        APPROVE = 'APPROVE', 'Approve and Publish to Discovery'
        OPEN_COLLAB = 'OPEN_COLLAB', 'Approve & Open for University Collaboration'
        REJECT = 'REJECT', 'Reject Submission'

    action = forms.ChoiceField(
        choices=Action.choices,
        widget=forms.RadioSelect(attrs={'class': 'mr-2 text-bronze focus:ring-bronze'})
    )
    rejection_reason = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'rows': 3,
            'placeholder': 'State specific reasons for rejection (e.g. lacks geographic specifics, outside platform scope, duplicate submission)...',
            'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm'
        }),
        help_text="Mandatory if rejecting the submission."
    )

    def clean(self):
        cleaned_data = super().clean()
        action = cleaned_data.get('action')
        reason = cleaned_data.get('rejection_reason', '').strip()

        if action == self.Action.REJECT and not reason:
            self.add_error('rejection_reason', "Please provide a clear reason for rejecting this challenge submission.")
        return cleaned_data
