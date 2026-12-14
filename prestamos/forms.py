import re
from datetime import date
from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from .models import Cliente, Prestamo, PlanPlazo


class RegistroClienteForm(UserCreationForm):
    first_name = forms.CharField(max_length=50, required=True, label="Nombre(s)")
    last_name = forms.CharField(max_length=50, required=True, label="Apellidos")
    email = forms.EmailField(required=True, label="Correo electrónico")
    telefono = forms.CharField(max_length=15, required=True, label="Teléfono")

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control'

    def clean_email(self):
        email = self.cleaned_data['email'].lower().strip()
        if User.objects.filter(username=email).exists() or User.objects.filter(email=email).exists():
            raise forms.ValidationError("Ya existe una cuenta registrada con este correo electrónico.")
        return email

    def save(self, commit=True):
        usuario = super().save(commit=False)
        email = self.cleaned_data['email'].lower().strip()
        usuario.username = email
        usuario.email = email
        usuario.first_name = self.cleaned_data['first_name']
        usuario.last_name = self.cleaned_data['last_name']
        if commit:
            usuario.save()
            Cliente.objects.create(
                usuario=usuario,
                telefono=self.cleaned_data['telefono']
            )
        return usuario


class LoginCorreoForm(AuthenticationForm):
    username = forms.EmailField(
        label="Correo electrónico",
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'ejemplo@correo.com'})
    )
    password = forms.CharField(
        label="Contraseña",
        widget=forms.PasswordInput(attrs={'class': 'form-control'})
    )


class SolicitudPrestamoForm(forms.ModelForm):
    identificacion = forms.CharField(
        max_length=18,
        min_length=18,
        required=True,
        label="Clave de Elector (INE)",
        widget=forms.TextInput(attrs={
            'class': 'form-control text-uppercase',
            'maxlength': '18',
            'placeholder': 'Ej. ABCD90010109H100 (18 caracteres)'
        })
    )
    direccion = forms.CharField(
        required=True,
        label="Dirección completa",
        widget=forms.Textarea(attrs={
            'class': 'form-control',
            'rows': 2,
            'placeholder': 'Calle, número, colonia, ciudad y C.P.'
        })
    )

    class Meta:
        model = Prestamo
        fields = ['plan', 'monto_solicitado']
        widgets = {
            'plan': forms.Select(attrs={'class': 'form-select'}),
            'monto_solicitado': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '500',
                'step': '100',
                'placeholder': 'Ej. 5000'
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['plan'].queryset = PlanPlazo.objects.filter(activo=True)

    def clean_identificacion(self):
        clave = self.cleaned_data['identificacion'].upper().strip()

        # Estructura oficial INE: 6 letras + 6 dígitos (AAMMDD) + 2 dígitos estado + H/M + 3 dígitos
        patron = r'^[A-Z]{6}\d{6}\d{2}[HM]\d{3}$'
        if not re.match(patron, clave):
            raise forms.ValidationError(
                "Ingresa una Clave de Elector válida de 18 caracteres (revisa el frente de tu INE)."
            )

        # Extraer fecha de nacimiento (AAMMDD) de las posiciones 6 a 12
        anio_2d = int(clave[6:8])
        mes = int(clave[8:10])
        dia = int(clave[10:12])

        hoy = date.today()
        siglo = 2000 if anio_2d <= (hoy.year % 100) else 1900
        anio_completo = siglo + anio_2d

        try:
            fecha_nac = date(anio_completo, mes, dia)
        except ValueError:
            raise forms.ValidationError("La fecha de nacimiento incluida en la Clave de Elector no es válida.")

        edad = hoy.year - fecha_nac.year - ((hoy.month, hoy.day) < (fecha_nac.month, fecha_nac.day))
        if edad < 18:
            raise forms.ValidationError(
                f"Lo sentimos, debes ser mayor de 18 años para solicitar un préstamo (edad detectada: {edad} años)."
            )

        return clave