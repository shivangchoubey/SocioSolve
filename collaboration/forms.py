from django import forms
from .models import Project, Milestone, ProgressUpdate, TeamMembership
from accounts.models import CustomUser


class ProgressUpdateForm(forms.ModelForm):
    class Meta:
        model = ProgressUpdate
        fields = ['title', 'description', 'progress_percentage', 'attachment']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'w-full px-3.5 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm',
                'placeholder': 'e.g. Completed field sensor calibration at pilot site'
            }),
            'description': forms.Textarea(attrs={
                'rows': 3,
                'class': 'w-full px-3.5 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm',
                'placeholder': 'Summarize technical progress, lab findings, and next steps...'
            }),
            'progress_percentage': forms.NumberInput(attrs={
                'min': 0,
                'max': 100,
                'class': 'w-full px-3.5 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm font-mono'
            }),
            'attachment': forms.ClearableFileInput(attrs={
                'class': 'w-full text-xs font-mono text-charcoal/70'
            }),
        }

    def clean_progress_percentage(self):
        pct = self.cleaned_data.get('progress_percentage')
        if pct is None or pct < 0 or pct > 100:
            raise forms.ValidationError("Progress percentage must be between 0 and 100.")
        return pct


class ProjectStatusForm(forms.Form):
    status = forms.ChoiceField(
        choices=Project.Status.choices,
        widget=forms.Select(attrs={
            'class': 'w-full px-3.5 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-xs font-mono'
        })
    )
    outcome_summary = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={
            'rows': 3,
            'class': 'w-full px-3.5 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-sm',
            'placeholder': 'Document measurable community impact, pilot metrics, and final handover notes...'
        })
    )

    def clean(self):
        cleaned = super().clean()
        status = cleaned.get('status')
        outcome = cleaned.get('outcome_summary', '').strip()
        if status == Project.Status.COMPLETED and not outcome:
            raise forms.ValidationError("Please provide an outcome summary before marking the project as Completed.")
        return cleaned


class MilestoneCreateForm(forms.ModelForm):
    class Meta:
        model = Milestone
        fields = ['title', 'description', 'target_date']
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'w-full px-3.5 py-2 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-xs',
                'placeholder': 'Milestone title...'
            }),
            'description': forms.TextInput(attrs={
                'class': 'w-full px-3.5 py-2 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-xs',
                'placeholder': 'Deliverable details (optional)...'
            }),
            'target_date': forms.DateInput(attrs={
                'type': 'date',
                'class': 'w-full px-3.5 py-2 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-xs font-mono'
            }),
        }


class AddTeamMemberForm(forms.Form):
    email = forms.EmailField(
        widget=forms.EmailInput(attrs={
            'class': 'w-full px-3.5 py-2 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-xs font-mono',
            'placeholder': 'student_or_faculty@university.edu'
        })
    )
    role_in_team = forms.CharField(
        max_length=120,
        initial='Researcher / Developer',
        widget=forms.TextInput(attrs={
            'class': 'w-full px-3.5 py-2 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-charcoal text-xs',
            'placeholder': 'e.g. Hardware Lead, Field Analyst'
        })
    )

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        user = CustomUser.objects.filter(email__iexact=email).first()
        if not user:
            raise forms.ValidationError("No registered SocioSolve user found with this email address.")
        return user
