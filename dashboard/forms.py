from django import forms
from django.contrib.auth import get_user_model
from django.forms import inlineformset_factory

from core.models import CommunityAnnouncement, Poll, PollOption, UserProfile
from events.models import Event
from gallery.models import Album, Category, MediaItem
from django.utils import timezone

User = get_user_model()
MAX_UPLOAD_MB = 50


class DateTimeInput(forms.DateTimeInput):
    input_type = 'datetime-local'

    def __init__(self, **kw):
        super().__init__(format='%Y-%m-%dT%H:%M', **kw)


class EventForm(forms.ModelForm):
    class Meta:
        model = Event
        fields = ['title', 'description', 'location', 'start_at', 'end_at', 'cover_image',
          'is_published', 'price', 'capacity', 'registration_deadline', 'payment_instructions']
        widgets = {'start_at': DateTimeInput(), 'end_at': DateTimeInput(),
                   'registration_deadline': DateTimeInput(),
                   'description': forms.Textarea(attrs={'rows': 6}),
                   'payment_instructions': forms.Textarea(attrs={'rows': 3,
                       'placeholder': 'e.g. Transfer to Account 0123456789, SMPR, then message the admins.'})}

    def clean_price(self):
        price = self.cleaned_data['price']
        if price is not None and price < 0:
            raise forms.ValidationError('Price cannot be negative.')
        return price

    def clean(self):
        data = super().clean()
        deadline, start = data.get('registration_deadline'), data.get('start_at')
        if deadline and start and deadline > start:
            self.add_error('registration_deadline', 'The deadline should be before the event starts.')
        return data

class AnnouncementForm(forms.ModelForm):
    class Meta:
        model = CommunityAnnouncement
        fields = ['title', 'message', 'is_pinned', 'is_published']
        widgets = {'message': forms.Textarea(attrs={'rows': 6})}


class MembershipForm(forms.ModelForm):
    first_name = forms.CharField(required=False)
    last_name = forms.CharField(required=False)

    class Meta:
        model = UserProfile
        fields = ['membership_status', 'membership_expires']
        widgets = {'membership_expires': forms.DateInput(attrs={'type': 'date'}, format='%Y-%m-%d')}


# ---- Gallery ----
class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleFileField(forms.FileField):
    def __init__(self, *args, **kwargs):
        kwargs.setdefault('widget', MultipleFileInput(attrs={'accept': 'image/*,video/*'}))
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        single = super().clean
        if isinstance(data, (list, tuple)):
            return [single(d, initial) for d in data]
        return [single(data, initial)]


class MediaUploadForm(forms.Form):
    files = MultipleFileField()
    album = forms.ModelChoiceField(Album.objects.all(), required=False)
    category = forms.ModelChoiceField(Category.objects.all(), required=False)
    caption = forms.CharField(max_length=255, required=False,
                              help_text='Applied to every file in this upload. Edit individually later.')

    def clean_files(self):
        from gallery.models import validate_media
        files = self.cleaned_data['files']
        for f in files:
            validate_media(f)
            if f.size > MAX_UPLOAD_MB * 1024 * 1024:
                raise forms.ValidationError(f'{f.name} is larger than {MAX_UPLOAD_MB}MB.')
        return files


class MediaEditForm(forms.ModelForm):
    class Meta:
        model = MediaItem
        fields = ['caption', 'album', 'category']


class AlbumForm(forms.ModelForm):
    cover = forms.ModelChoiceField(
        queryset=MediaItem.objects.none(),
        required=False,
        empty_label='Automatic (newest photo)',
        widget=forms.RadioSelect,
    )

    class Meta:
        model = Album
        fields = ['title', 'description', 'cover']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Only photos that are already in this album can be its cover
        if self.instance.pk:
            self.fields['cover'].queryset = self.instance.items.filter(media_type=MediaItem.IMAGE)


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name', 'color']
        widgets = {'color': forms.RadioSelect}


# ---- Polls ----
class PollForm(forms.ModelForm):
    announce_results = forms.BooleanField(
        required=False,
        label='Also announce the results in Community',
        help_text='Posts a pinned announcement when you publish.',
    )

    class Meta:
        model = Poll
        fields = ['question', 'description', 'allow_multiple', 'accepts_nominations',
                  'closes_at', 'is_active', 'results_published']
        widgets = {'closes_at': DateTimeInput(), 'description': forms.Textarea(attrs={'rows': 3})}

    def clean(self):
        data = super().clean()
        if data.get('results_published'):
            closes = data.get('closes_at')
            still_open = data.get('is_active') and (closes is None or closes > timezone.now())
            if still_open:
                self.add_error(
                    'results_published',
                    'Close the poll first: untick Active, or set a closing time that has already passed.',
                )
        self.instance._announce_results = bool(data.get('announce_results'))
        return data


PollOptionFormSet = inlineformset_factory(
    Poll,
    PollOption,
    fields=['text'],
    extra=4,
    min_num=0,
    validate_min=False,
    can_delete=True,
)