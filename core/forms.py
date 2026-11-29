import re
 
from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import PasswordChangeForm
 
User = get_user_model()
 
MAX_INSTAGRAM_HANDLES = 5
IG_HANDLE_RE = re.compile(r'^[A-Za-z0-9._]{1,30}$')
IG_URL_PREFIX_RE = re.compile(
    r'^(?:https?://)?(?:www\.)?instagram\.com/', re.IGNORECASE
)
 
 
class ProfileUpdateForm(forms.Form):
    first_name = forms.CharField(
        max_length=150,
        required=False,
        label='First name',
        widget=forms.TextInput(attrs={
            'placeholder': 'First name',
            'autocomplete': 'given-name',
        }),
    )
    last_name = forms.CharField(
        max_length=150,
        required=False,
        label='Last name',
        widget=forms.TextInput(attrs={
            'placeholder': 'Last name',
            'autocomplete': 'family-name',
        }),
    )
    email = forms.EmailField(
        label='Email address',
        widget=forms.EmailInput(attrs={
            'placeholder': 'you@example.com',
            'autocomplete': 'email',
        }),
    )
    instagram_handles = forms.CharField(
        max_length=400,
        required=False,
        label='Instagram handles',
        help_text='Add one or more, separated by commas. No @ needed.',
        widget=forms.TextInput(attrs={
            'placeholder': 'yourhandle, anotherhandle',
            'autocomplete': 'off',
        }),
    )
 
    def __init__(self, *args, user, profile, **kwargs):
        self.user = user
        self.profile = profile
        kwargs.setdefault('initial', {
            'first_name': user.first_name,
            'last_name': user.last_name,
            'email': user.email,
            'instagram_handles': ', '.join(profile.instagram_list),
        })
        super().__init__(*args, **kwargs)
 
    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        taken = User.objects.filter(email__iexact=email).exclude(pk=self.user.pk)
        if taken.exists():
            raise forms.ValidationError('This email is already in use.')
        return email
 
    def clean_instagram_handles(self):
        raw = self.cleaned_data.get('instagram_handles', '')
        handles = []
 
        for token in re.split(r'[,\s;]+', raw):
            token = token.strip()
            if not token:
                continue
 
            # Accept pasted links like https://instagram.com/name/
            token = IG_URL_PREFIX_RE.sub('', token)
            token = re.split(r'[/?#]', token)[0]
            token = token.lstrip('@').lower()
 
            if not IG_HANDLE_RE.match(token):
                raise forms.ValidationError(
                    f'"{token}" does not look like a valid Instagram handle.'
                )
            if token not in handles:
                handles.append(token)
 
        if len(handles) > MAX_INSTAGRAM_HANDLES:
            raise forms.ValidationError(
                f'You can add up to {MAX_INSTAGRAM_HANDLES} Instagram handles.'
            )
 
        return ','.join(handles)
 
    def save(self):
        data = self.cleaned_data
 
        self.user.first_name = data['first_name'].strip()
        self.user.last_name = data['last_name'].strip()
        self.user.email = data['email']
        self.user.save(update_fields=['first_name', 'last_name', 'email'])
 
        self.profile.instagram_handles = data['instagram_handles']
        self.profile.save(update_fields=['instagram_handles', 'updated_at'])
 
 
class StyledPasswordChangeForm(PasswordChangeForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
 
        self.fields['old_password'].label = 'Current password'
        self.fields['new_password1'].label = 'New password'
        self.fields['new_password2'].label = 'Confirm new password'
        self.fields['new_password1'].help_text = ''
 
        self.fields['old_password'].widget.attrs.update({
            'placeholder': 'Current password',
            'autocomplete': 'current-password',
        })
        self.fields['new_password1'].widget.attrs.update({
            'placeholder': 'New password',
            'autocomplete': 'new-password',
        })
        self.fields['new_password2'].widget.attrs.update({
            'placeholder': 'Repeat new password',
            'autocomplete': 'new-password',
        })