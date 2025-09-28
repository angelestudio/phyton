from django import forms
from django.contrib.auth.models import User
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError
from django.db import transaction
from .models import Estudiante, Profesor, Curso, Inscripcion, Post
from .utils import generate_secure_password, send_password_reset_email



class PostForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ['title', 'content']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Título'}),
            'content': forms.Textarea(attrs={'class': 'form-control', 'rows': 5, 'placeholder': 'Escribe tu post...'}),
        }

        
class EstudianteForm(forms.ModelForm):
    """Formulario para crear y editar estudiantes"""
    
    # Campos del usuario relacionado
    first_name = forms.CharField(
        max_length=30,
        label='Nombres',
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    last_name = forms.CharField(
        max_length=30,
        label='Apellidos',
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    email = forms.EmailField(
        label='Correo Electrónico',
        widget=forms.EmailInput(attrs={'class': 'form-control'})
    )
    
    class Meta:
        model = Estudiante
        fields = [
            'tipo_documento', 'numero_documento', 'fecha_nacimiento', 'genero',
            'telefono', 'direccion', 'codigo_estudiante', 'fecha_ingreso', 'estado',
            'contacto_emergencia_nombre', 'contacto_emergencia_telefono', 'contacto_emergencia_relacion'
        ]
        widgets = {
            'tipo_documento': forms.Select(attrs={'class': 'form-select'}),
            'numero_documento': forms.TextInput(attrs={'class': 'form-control'}),
            'fecha_nacimiento': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'genero': forms.Select(attrs={'class': 'form-select'}),
            'telefono': forms.TextInput(attrs={'class': 'form-control'}),
            'direccion': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'codigo_estudiante': forms.TextInput(attrs={'class': 'form-control'}),
            'fecha_ingreso': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'estado': forms.Select(attrs={'class': 'form-select'}),
            'contacto_emergencia_nombre': forms.TextInput(attrs={'class': 'form-control'}),
            'contacto_emergencia_telefono': forms.TextInput(attrs={'class': 'form-control'}),
            'contacto_emergencia_relacion': forms.TextInput(attrs={'class': 'form-control'}),
        }
    
    def __init__(self, *args, **kwargs):
        user_instance = kwargs.pop('user_instance', None)
        self.request = kwargs.pop('request', None)  # Capturar request para generar URLs correctas
        super().__init__(*args, **kwargs)
        
        # Si existe una instancia de usuario, pre-llenar los campos
        if user_instance:
            self.fields['first_name'].initial = user_instance.first_name
            self.fields['last_name'].initial = user_instance.last_name
            self.fields['email'].initial = user_instance.email
    
    def clean_numero_documento(self):
        numero_documento = self.cleaned_data['numero_documento']
        
        # Verificar si ya existe un estudiante con este número de documento
        existing_estudiante = Estudiante.objects.filter(numero_documento=numero_documento)
        if self.instance.pk:
            existing_estudiante = existing_estudiante.exclude(pk=self.instance.pk)
        
        if existing_estudiante.exists():
            raise ValidationError('Ya existe un estudiante con este número de documento.')
        
        return numero_documento
    
    def clean_email(self):
        email = self.cleaned_data['email']
        
        # Verificar si ya existe un usuario con este email
        existing_user = User.objects.filter(email=email)
        if self.instance.pk and hasattr(self.instance, 'usuario'):
            existing_user = existing_user.exclude(pk=self.instance.usuario.pk)
        
        if existing_user.exists():
            raise ValidationError('Ya existe un usuario con este correo electrónico.')
        
        return email
    
    def save(self, commit=True):
        estudiante = super().save(commit=False)
        is_new_user = False
        
        with transaction.atomic():
            # Crear o actualizar el usuario
            if hasattr(estudiante, 'usuario') and estudiante.usuario:
                # Actualizar usuario existente
                user = estudiante.usuario
                # Solo actualizar username si el documento cambió
                new_username = self.cleaned_data['numero_documento']
                if user.username != new_username:
                    # Verificar que el nuevo username no esté en uso
                    if User.objects.filter(username=new_username).exclude(pk=user.pk).exists():
                        raise ValidationError('El número de documento ya está en uso como nombre de usuario.')
                    user.username = new_username
            else:
                # Crear nuevo usuario
                username = self.cleaned_data['numero_documento']
                
                # Verificar que el username no esté en uso
                if User.objects.filter(username=username).exists():
                    raise ValidationError('El número de documento ya está en uso como nombre de usuario.')
                
                # Generar contraseña segura aleatoria
                secure_password = generate_secure_password()
                
                # Crear usuario con contraseña segura
                user = User.objects.create_user(
                    username=username,
                    email=self.cleaned_data['email'],
                    first_name=self.cleaned_data['first_name'],
                    last_name=self.cleaned_data['last_name'],
                    password=secure_password
                )
                estudiante.usuario = user
                is_new_user = True
            
            # Actualizar datos del usuario
            user.first_name = self.cleaned_data['first_name']
            user.last_name = self.cleaned_data['last_name']
            user.email = self.cleaned_data['email']
            user.save()
            
            if commit:
                estudiante.save()
                
                # Para nuevos usuarios: primero invalidar la contraseña, luego enviar email
                if is_new_user:
                    try:
                        # Marcar que el usuario debe cambiar su contraseña en el primer login
                        user.set_unusable_password()  # Hace que la contraseña actual sea inutilizable
                        user.save()
                        
                        # Enviar email de configuración de contraseña DESPUÉS de invalidar la contraseña
                        send_password_reset_email(user, request=self.request)
                    except Exception as e:
                        print(f"Error enviando email de configuración: {e}")
                        # En caso de error en el email, la contraseña ya fue invalidada correctamente
        
        return estudiante


class ProfesorForm(forms.ModelForm):
    """Formulario para crear y editar profesores"""
    
    # Campos del usuario relacionado
    first_name = forms.CharField(
        max_length=30,
        label='Nombres',
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    last_name = forms.CharField(
        max_length=30,
        label='Apellidos',
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    email = forms.EmailField(
        label='Correo Electrónico',
        widget=forms.EmailInput(attrs={'class': 'form-control'})
    )
    
    class Meta:
        model = Profesor
        fields = [
            'cedula', 'telefono', 'direccion', 'especialidad', 'titulo',
            'experiencia_anos', 'codigo_profesor', 'fecha_ingreso', 'activo'
        ]
        widgets = {
            'cedula': forms.TextInput(attrs={'class': 'form-control'}),
            'telefono': forms.TextInput(attrs={'class': 'form-control'}),
            'direccion': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'especialidad': forms.TextInput(attrs={'class': 'form-control'}),
            'titulo': forms.TextInput(attrs={'class': 'form-control'}),
            'experiencia_anos': forms.NumberInput(attrs={'class': 'form-control'}),
            'codigo_profesor': forms.TextInput(attrs={'class': 'form-control'}),
            'fecha_ingreso': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'activo': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class CursoForm(forms.ModelForm):
    """Formulario para crear y editar cursos"""
    
    class Meta:
        model = Curso
        fields = [
            'codigo_curso', 'nombre', 'descripcion', 'nivel', 'modalidad',
            'duracion_horas', 'creditos', 'profesor', 'capacidad_maxima',
            'fecha_inicio', 'fecha_fin', 'estado'
        ]
        widgets = {
            'codigo_curso': forms.TextInput(attrs={'class': 'form-control'}),
            'nombre': forms.TextInput(attrs={'class': 'form-control'}),
            'descripcion': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'nivel': forms.Select(attrs={'class': 'form-select'}),
            'modalidad': forms.Select(attrs={'class': 'form-select'}),
            'duracion_horas': forms.NumberInput(attrs={'class': 'form-control'}),
            'creditos': forms.NumberInput(attrs={'class': 'form-control'}),
            'profesor': forms.Select(attrs={'class': 'form-select'}),
            'capacidad_maxima': forms.NumberInput(attrs={'class': 'form-control'}),
            'fecha_inicio': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'fecha_fin': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'estado': forms.Select(attrs={'class': 'form-select'}),
        }


class InscripcionForm(forms.ModelForm):
    """Formulario para gestionar inscripciones"""
    
    class Meta:
        model = Inscripcion
        fields = ['estudiante', 'curso', 'estado', 'calificacion_final', 'observaciones']
        widgets = {
            'estudiante': forms.Select(attrs={'class': 'form-select'}),
            'curso': forms.Select(attrs={'class': 'form-select'}),
            'estado': forms.Select(attrs={'class': 'form-select'}),
            'calificacion_final': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0', 'max': '5'}),
            'observaciones': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }