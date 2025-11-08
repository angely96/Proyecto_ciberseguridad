import re
from django.core.exceptions import ValidationError
from django.utils.translation import gettext as _

class StrongPasswordValidator:
    """
    Reglas:
    - Al menos 1 mayúscula, 1 minúscula, 1 dígito y 1 símbolo.
    - No aceptar contraseñas comunes evidentes (lista corta de ejemplo).
    """
    COMMON = {"123456", "password", "qwerty", "abc123", "111111", "12345678",
                "admin", "iloveyou", "123123", "000000", "password1", "welcome"}

    def validate(self, password, user=None):
        if password.lower() in self.COMMON:
            raise ValidationError(_("La contraseña es demasiado común."))

        if not re.search(r'[A-Z]', password):
            raise ValidationError(_("Debe incluir al menos una mayúscula."))
        if not re.search(r'[a-z]', password):
            raise ValidationError(_("Debe incluir al menos una minúscula."))
        if not re.search(r'\d', password):
            raise ValidationError(_("Debe incluir al menos un dígito."))
        if not re.search(r'[^\w]', password):
            raise ValidationError(_("Debe incluir al menos un símbolo (p.ej., !@#$%)."))

    def get_help_text(self):
        return _("Requiere mayúscula, minúscula, dígito y símbolo; no usar contraseñas comunes.")
