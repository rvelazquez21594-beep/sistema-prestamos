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
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'tu@correo.com'})
    )
    password = forms.CharField(
        label="Contraseña",
        widget=forms.PasswordInput(attrs={'class': 'form-control'})
    )


class SolicitudPrestamoForm(forms.ModelForm):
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
        fields = ['plan', 'monto_solicitado', 'motivo', 'archivo_ine']
        widgets = {
            'plan': forms.Select(attrs={'class': 'form-select'}),
            'monto_solicitado': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': '2000',
                'max': '50000',
                'step': '100',
                'placeholder': 'Ej. 5000'
            }),
            'motivo': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Describe brevemente para qué utilizarás el préstamo (ej. remodelación, negocio, gastos médicos)...'
            }),
            'archivo_ine': forms.ClearableFileInput(attrs={
                'class': 'form-control',
                'accept': '.jpg,.jpeg,.png,.pdf'
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['plan'].queryset = PlanPlazo.objects.filter(activo=True)
        self.fields['motivo'].required = True
        self.fields['archivo_ine'].required = True
        if not self.instance.pk:
            self.initial.setdefault('motivo', '')

    def clean_motivo(self):
        motivo = self.cleaned_data.get('motivo', '').strip()
        if len(motivo) < 10:
            raise forms.ValidationError("Por favor describe el motivo del préstamo con al menos 10 caracteres.")
        return motivo

    def clean_archivo_ine(self):
        archivo = self.cleaned_data.get('archivo_ine')
        if not archivo:
            raise forms.ValidationError("Debes adjuntar tu identificación oficial (INE) en imagen o PDF.")
        if archivo.size > 5 * 1024 * 1024:
            raise forms.ValidationError("El archivo de tu INE no debe superar los 5 MB.")
        return archivo