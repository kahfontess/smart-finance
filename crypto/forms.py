from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password


class RegistrationForm(forms.Form):
    email = forms.EmailField(max_length=150)
    password = forms.CharField(widget=forms.PasswordInput)
    confirm_password = forms.CharField(widget=forms.PasswordInput)

    def clean_email(self):
        email = self.cleaned_data['email'].strip().casefold()
        if get_user_model().objects.filter(username=email).exists():
            raise forms.ValidationError('Este e-mail já está cadastrado.')
        return email

    def clean(self):
        data = super().clean()
        password = data.get('password')
        if password and password != data.get('confirm_password'):
            self.add_error('confirm_password', 'As senhas são diferentes.')
        if password:
            user = get_user_model()(username=data.get('email', ''), email=data.get('email', ''))
            try:
                validate_password(password, user)
            except forms.ValidationError as error:
                self.add_error('password', error)
        return data
