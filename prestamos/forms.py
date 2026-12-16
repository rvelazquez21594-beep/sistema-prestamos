from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from .models import Cliente, Prestamo


class RegistroClienteForm(UserCreationForm):
    first_name = forms.CharField(
        max_length=150,
        required=True,
        label="Nombre(s)",
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Tu nombre'})
    )
    last_name = forms.CharField(
        max_length=150,
        required=True,
        label="Apellidos",
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Tus apellidos'})
    )
    email = forms.EmailField(
        required=True,
        label="Correo electrónico",
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'correo@ejemplo.com'})
    )
    telefono = forms.CharField(
        max_length=20,
        required=True,
        label="Teléfono",
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': '10 dígitos'})
    )

    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'password1', 'password2', 'telefono']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name, field in self.fields.items():
            if 'class' not in field.widget.attrs:
                field.widget.attrs['class'] = 'form-control'

    def clean_email(self):
        email = self.cleaned_data.get('email', '').strip().lower()
        if User.objects.filter(email__iexact=email).exists() or User.objects.filter(username__iexact=email).exists():
            raise forms.ValidationError("Este correo electrónico ya está registrado.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        email = self.cleaned_data['email'].strip().lower()
        user.username = email
        user.email = email
        user.first_name = self.cleaned_data['first_name']
        user.last_name = self.cleaned_data['last_name']
        if commit:
            user.save()
            Cliente.objects.get_or_create(
                usuario=user,
                defaults={'telefono': self.cleaned_data.get('telefono', '')}
            )
        return user


class LoginCorreoForm(AuthenticationForm):
    username = forms.EmailField(
        label="Correo electrónico",
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'correo@ejemplo.com',
            'autofocus': True
        })
    )
    password = forms.CharField(
        label="Contraseña",
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Tu contraseña'
        })
    )

    def clean(self):
        correo = self.cleaned_data.get('username')
        password = self.cleaned_data.get('password')
        if correo and password:
            usuario = User.objects.filter(email__iexact=correo).first()
            if usuario:
                self.cleaned_data['username'] = usuario.username
        return super().clean()


class SolicitudPrestamoForm(forms.ModelForm):
    class Meta:
        model = Prestamo
        fields = ['plan', 'monto_solicitado', 'motivo', 'archivo_ine', 'direccion']
        labels = {
            'plan': 'Plazo y tasa elegidos',
            'monto_solicitado': 'Monto solicitado ($)',
            'motivo': 'Motivo del préstamo',
            'archivo_ine': 'Identificación oficial (INE)',
            'direccion': 'Dirección completa',
        }
        widgets = {
            'plan': forms.Select(attrs={'class': 'form-select'}),
            'monto_solicitado': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '500',
                'placeholder': 'Ej. 5000'
            }),
            'motivo': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Describe brevemente para qué utilizarás el préstamo...'
            }),
            'archivo_ine': forms.ClearableFileInput(attrs={
                'class': 'form-control',
                'accept': '.jpg,.jpeg,.png,.pdf'
            }),
            'direccion': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 2,
                'placeholder': 'Calle, número, colonia, ciudad y C.P.',
                'required': True,
            }),
        }

    def clean_direccion(self):
        direccion = self.cleaned_data.get('direccion', '').strip()
        if not direccion:
            raise forms.ValidationError("La dirección completa es obligatoria.")
        return direccion