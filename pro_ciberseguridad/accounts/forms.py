from django import forms
from django.contrib.auth.forms import UserCreationForm, PasswordResetForm
from django.contrib.auth import get_user_model

User = get_user_model()

class SignUpForm(UserCreationForm):
    email = forms.EmailField(required=True, help_text="Usa un email válido.")

    class Meta:
        model = User
        fields = ("username", "email", "password1", "password2")

    def clean_email(self):
        email = self.cleaned_data['email'].lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Ya existe una cuenta con este email.")
        return email


class UsernameOrEmailPasswordResetForm(PasswordResetForm):
    """
    Permite escribir CORREO o USUARIO en el mismo campo.
    En dev, con EMAIL_BACKEND=console, el enlace aparece en la consola
    aunque el correo no exista realmente.
    """
    # mantenemos el nombre 'email' para compatibilidad con PasswordResetView.save()
    email = forms.CharField(
        label="Correo o usuario",
        widget=forms.TextInput(attrs={"autocomplete": "email"}),
    )

    def clean_email(self):
        # normalizamos espacios y minúsculas (útil para email)
        return self.cleaned_data["email"].strip()

    def get_users(self, value):
        """
        Sobrescribe la búsqueda:
        - Si 'value' contiene '@' -> busca por email (case-insensitive)
        - Si no -> busca por username (case-insensitive)
        Devuelve usuarios activos con contraseña usable, como el form original.
        """
        query = {}
        if "@" in value:
            query = {"email__iexact": value}
        else:
            query = {"username__iexact": value}

        return (
            u for u in User._default_manager.filter(**query)
            if u.is_active and u.has_usable_password()
        )
