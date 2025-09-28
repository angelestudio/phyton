from django.db import models
from django.contrib.auth.models import User
from django.urls import reverse
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone

class Profesor(models.Model):
    """Modelo para gestionar información de profesores/instructores"""
    
    # Información personal
    usuario = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profesor')
    cedula = models.CharField(max_length=20, unique=True, verbose_name='Cédula')
    telefono = models.CharField(max_length=15, blank=True, verbose_name='Teléfono')
    direccion = models.TextField(blank=True, verbose_name='Dirección')
    
    # Información académica
    especialidad = models.CharField(max_length=100, verbose_name='Especialidad')
    titulo = models.CharField(max_length=150, verbose_name='Título Académico')
    experiencia_anos = models.PositiveIntegerField(
        validators=[MinValueValidator(0), MaxValueValidator(50)],
        verbose_name='Años de Experiencia'
    )
    
    # Información institucional
    codigo_profesor = models.CharField(max_length=20, unique=True, verbose_name='Código de Profesor')
    fecha_ingreso = models.DateField(verbose_name='Fecha de Ingreso')
    activo = models.BooleanField(default=True, verbose_name='Activo')
    
    # Metadatos
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Profesor'
        verbose_name_plural = 'Profesores'
        ordering = ['usuario__last_name', 'usuario__first_name']
    
    def __str__(self):
        return f"{self.usuario.first_name} {self.usuario.last_name} - {self.especialidad}"
    
    def get_absolute_url(self):
        return reverse('profesor_detail', kwargs={'pk': self.pk})
    
    @property
    def nombre_completo(self):
        return f"{self.usuario.first_name} {self.usuario.last_name}"


class Curso(models.Model):
    """Modelo para gestionar cursos y programas académicos"""
    
    NIVEL_CHOICES = [
        ('basico', 'Básico'),
        ('intermedio', 'Intermedio'),
        ('avanzado', 'Avanzado'),
        ('especializacion', 'Especialización'),
    ]
    
    MODALIDAD_CHOICES = [
        ('presencial', 'Presencial'),
        ('virtual', 'Virtual'),
        ('mixta', 'Mixta'),
    ]
    
    ESTADO_CHOICES = [
        ('activo', 'Activo'),
        ('inactivo', 'Inactivo'),
        ('en_desarrollo', 'En Desarrollo'),
        ('finalizado', 'Finalizado'),
    ]
    
    # Información básica
    codigo_curso = models.CharField(max_length=20, unique=True, verbose_name='Código del Curso')
    nombre = models.CharField(max_length=200, verbose_name='Nombre del Curso')
    descripcion = models.TextField(verbose_name='Descripción')
    
    # Información académica
    nivel = models.CharField(max_length=20, choices=NIVEL_CHOICES, verbose_name='Nivel')
    modalidad = models.CharField(max_length=20, choices=MODALIDAD_CHOICES, verbose_name='Modalidad')
    duracion_horas = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(2000)],
        verbose_name='Duración en Horas'
    )
    creditos = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(20)],
        verbose_name='Créditos'
    )
    
    # Información de gestión
    profesor = models.ForeignKey(
        Profesor, 
        on_delete=models.CASCADE, 
        related_name='cursos',
        verbose_name='Profesor Asignado'
    )
    capacidad_maxima = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(100)],
        verbose_name='Capacidad Máxima'
    )
    fecha_inicio = models.DateField(verbose_name='Fecha de Inicio')
    fecha_fin = models.DateField(verbose_name='Fecha de Finalización')
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='activo', verbose_name='Estado')
    
    # Metadatos
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Curso'
        verbose_name_plural = 'Cursos'
        ordering = ['fecha_inicio', 'nombre']
    
    def __str__(self):
        return f"{self.codigo_curso} - {self.nombre}"
    
    def get_absolute_url(self):
        return reverse('curso_detail', kwargs={'pk': self.pk})
    
    @property
    def estudiantes_inscritos_count(self):
        return self.inscripciones.filter(estado='activa').count()
    
    @property
    def cupos_disponibles(self):
        return self.capacidad_maxima - self.estudiantes_inscritos_count


class Estudiante(models.Model):
    """Modelo para gestionar información de estudiantes"""
    
    TIPO_DOCUMENTO_CHOICES = [
        ('cc', 'Cédula de Ciudadanía'),
        ('ti', 'Tarjeta de Identidad'),
        ('ce', 'Cédula de Extranjería'),
        ('pasaporte', 'Pasaporte'),
    ]
    
    GENERO_CHOICES = [
        ('M', 'Masculino'),
        ('F', 'Femenino'),
        ('O', 'Otro'),
    ]
    
    ESTADO_CHOICES = [
        ('activo', 'Activo'),
        ('inactivo', 'Inactivo'),
        ('graduado', 'Graduado'),
        ('retirado', 'Retirado'),
    ]
    
    # Información personal
    usuario = models.OneToOneField(User, on_delete=models.CASCADE, related_name='estudiante')
    tipo_documento = models.CharField(max_length=20, choices=TIPO_DOCUMENTO_CHOICES, verbose_name='Tipo de Documento')
    numero_documento = models.CharField(max_length=20, unique=True, verbose_name='Número de Documento')
    fecha_nacimiento = models.DateField(verbose_name='Fecha de Nacimiento')
    genero = models.CharField(max_length=1, choices=GENERO_CHOICES, verbose_name='Género')
    telefono = models.CharField(max_length=15, blank=True, verbose_name='Teléfono')
    direccion = models.TextField(blank=True, verbose_name='Dirección')
    
    # Información académica
    codigo_estudiante = models.CharField(max_length=20, unique=True, verbose_name='Código de Estudiante')
    fecha_ingreso = models.DateField(verbose_name='Fecha de Ingreso')
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='activo', verbose_name='Estado')
    
    # Información de contacto de emergencia
    contacto_emergencia_nombre = models.CharField(max_length=100, blank=True, verbose_name='Nombre Contacto de Emergencia')
    contacto_emergencia_telefono = models.CharField(max_length=15, blank=True, verbose_name='Teléfono Contacto de Emergencia')
    contacto_emergencia_relacion = models.CharField(max_length=50, blank=True, verbose_name='Relación Contacto de Emergencia')
    
    # Metadatos
    fecha_creacion = models.DateTimeField(auto_now_add=True)
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Estudiante'
        verbose_name_plural = 'Estudiantes'
        ordering = ['usuario__last_name', 'usuario__first_name']
    
    def __str__(self):
        return f"{self.codigo_estudiante} - {self.usuario.first_name} {self.usuario.last_name}"
    
    def get_absolute_url(self):
        return reverse('estudiante_detail', kwargs={'pk': self.pk})
    
    @property
    def nombre_completo(self):
        return f"{self.usuario.first_name} {self.usuario.last_name}"
    
    @property
    def edad(self):
        from datetime import date
        today = date.today()
        return today.year - self.fecha_nacimiento.year - ((today.month, today.day) < (self.fecha_nacimiento.month, self.fecha_nacimiento.day))


class Inscripcion(models.Model):
    """Modelo para gestionar inscripciones de estudiantes en cursos"""
    
    ESTADO_CHOICES = [
        ('activa', 'Activa'),
        ('completada', 'Completada'),
        ('retirada', 'Retirada'),
        ('suspendida', 'Suspendida'),
    ]
    
    # Relaciones principales
    estudiante = models.ForeignKey(
        Estudiante, 
        on_delete=models.CASCADE, 
        related_name='inscripciones',
        verbose_name='Estudiante'
    )
    curso = models.ForeignKey(
        Curso, 
        on_delete=models.CASCADE, 
        related_name='inscripciones',
        verbose_name='Curso'
    )
    
    # Información de la inscripción
    fecha_inscripcion = models.DateTimeField(auto_now_add=True, verbose_name='Fecha de Inscripción')
    estado = models.CharField(max_length=20, choices=ESTADO_CHOICES, default='activa', verbose_name='Estado')
    fecha_finalizacion = models.DateTimeField(null=True, blank=True, verbose_name='Fecha de Finalización')
    
    # Información académica
    calificacion_final = models.DecimalField(
        max_digits=4, 
        decimal_places=2, 
        null=True, 
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(5)],
        verbose_name='Calificación Final'
    )
    observaciones = models.TextField(blank=True, verbose_name='Observaciones')
    
    # Metadatos
    fecha_actualizacion = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = 'Inscripción'
        verbose_name_plural = 'Inscripciones'
        unique_together = ['estudiante', 'curso']  # Un estudiante no puede inscribirse dos veces al mismo curso
        ordering = ['-fecha_inscripcion']
    
    def __str__(self):
        return f"{self.estudiante.nombre_completo} - {self.curso.nombre}"
    
    def get_absolute_url(self):
        return reverse('inscripcion_detail', kwargs={'pk': self.pk})
    
    @property
    def esta_aprobada(self):
        return self.calificacion_final is not None and self.calificacion_final >= 3.0
    

  
class Post(models.Model):
    author = models.ForeignKey(User, on_delete=models.CASCADE, related_name='posts')
    title = models.CharField(max_length=200)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)  # hora de publicación

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} - {self.author.get_full_name() or self.author.username}"  