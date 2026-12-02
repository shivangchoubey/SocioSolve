from django import forms
from .models import IndustryProfile, PartnershipRequest, Sponsorship


class IndustryProfileForm(forms.ModelForm):
    class Meta:
        model = IndustryProfile
        fields = ['company_name', 'industry_sector', 'location', 'website', 'contact_email', 'description', 'expertise']
        widgets = {
            'company_name': forms.TextInput(attrs={'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-sm'}),
            'industry_sector': forms.TextInput(attrs={'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-sm', 'placeholder': 'e.g. Clean Energy, Agritech, MedTech'}),
            'location': forms.TextInput(attrs={'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-sm'}),
            'website': forms.URLInput(attrs={'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-sm'}),
            'contact_email': forms.EmailInput(attrs={'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-sm'}),
            'description': forms.Textarea(attrs={'rows': 3, 'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-sm'}),
            'expertise': forms.Textarea(attrs={'rows': 2, 'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-sm'}),
        }


class PartnershipRequestForm(forms.ModelForm):
    class Meta:
        model = PartnershipRequest
        fields = ['project', 'challenge', 'partnership_type', 'proposed_contribution']
        widgets = {
            'project': forms.Select(attrs={'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-sm'}),
            'challenge': forms.Select(attrs={'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-sm'}),
            'partnership_type': forms.Select(attrs={'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-sm'}),
            'proposed_contribution': forms.Textarea(attrs={'rows': 3, 'class': 'w-full px-4 py-2.5 bg-ivory border border-espresso/20 focus:border-bronze focus:outline-none text-sm', 'placeholder': 'Describe mentorship hours, hardware access, or seed grant support...'}),
        }

    def clean(self):
        cleaned = super().clean()
        if not cleaned.get('project') and not cleaned.get('challenge'):
            raise forms.ValidationError("Please select either an active Project or an open Challenge to partner with.")
        return cleaned
