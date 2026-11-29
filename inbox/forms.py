from django import forms

from .models import Conversation


class NewConversationForm(forms.Form):
    category = forms.ChoiceField(
        choices=Conversation.Category.choices, initial=Conversation.Category.QUESTION,
        widget=forms.RadioSelect,
    )
    subject = forms.CharField(
        max_length=120, widget=forms.TextInput(attrs={'placeholder': 'What is this about?', 'autocomplete': 'off'}),
    )
    body = forms.CharField(
        max_length=2000, label='Message',
        widget=forms.Textarea(attrs={'rows': 6, 'placeholder': 'Write your message here. Only the SMPR admin team can read it.'}),
    )

    def clean_subject(self):
        return self.cleaned_data['subject'].strip()

    def clean_body(self):
        body = self.cleaned_data['body'].strip()
        if not body:
            raise forms.ValidationError('Please write a message.')
        return body


class ReplyForm(forms.Form):
    body = forms.CharField(max_length=2000, widget=forms.Textarea(attrs={'rows': 1, 'placeholder': 'Write a reply…'}))

    def clean_body(self):
        body = self.cleaned_data['body'].strip()
        if not body:
            raise forms.ValidationError('Please write a message.')
        return body
