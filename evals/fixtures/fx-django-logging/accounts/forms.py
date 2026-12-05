from django import forms


class RegisterForm(forms.Form):
    email = forms.EmailField()
    phone_number = forms.CharField(max_length=20)
    shipping_address = forms.CharField(max_length=255)
    password = forms.CharField(widget=forms.PasswordInput, min_length=10)


class ProfileForm(forms.Form):
    phone_number = forms.CharField(max_length=20)
    shipping_address = forms.CharField(max_length=255)
