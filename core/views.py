from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.db import transaction
from django.http import HttpResponseForbidden

from .models import Estudiante, Profesor, Curso, Inscripcion, Post
from .forms import EstudianteForm, ProfesorForm, CursoForm, InscripcionForm, PostForm


def home(request):
    """Vista principal del sitio"""
    return render(request, 'core/home.html')


@login_required
def dashboard(request):
    """Dashboard principal para usuarios autenticados"""
    # Estadísticas básicas
    total_estudiantes = Estudiante.objects.filter(estado='activo').count()
    total_profesores = Profesor.objects.filter(activo=True).count()
    total_cursos = Curso.objects.filter(estado='activo').count()
    total_inscripciones = Inscripcion.objects.filter(estado='activa').count()
    
    context = {
        'user': request.user,
        'total_estudiantes': total_estudiantes,
        'total_profesores': total_profesores,
        'total_cursos': total_cursos,
        'total_inscripciones': total_inscripciones,
    }
    return render(request, 'core/dashboard.html', context)


def register(request):
    """Vista para registro de nuevos usuarios"""
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            username = form.cleaned_data.get('username')
            messages.success(request, f'¡Cuenta creada exitosamente para {username}!')
            login(request, user)
            return redirect('dashboard')
        else:
            messages.error(request, 'Por favor corrige los errores en el formulario.')
    else:
        form = UserCreationForm()
    
    return render(request, 'registration/register.html', {'form': form})


# -------------------------
# CRUD de Estudiantes
# -------------------------
@login_required
def estudiante_list(request):
    """Lista de estudiantes con búsqueda y paginación"""
    query = request.GET.get('q')
    estado_filter = request.GET.get('estado')
    
    estudiantes = Estudiante.objects.select_related('usuario').all()
    
    if query:
        estudiantes = estudiantes.filter(
            Q(usuario__first_name__icontains=query) |
            Q(usuario__last_name__icontains=query) |
            Q(numero_documento__icontains=query) |
            Q(codigo_estudiante__icontains=query)
        )
    
    if estado_filter:
        estudiantes = estudiantes.filter(estado=estado_filter)
    
    estudiantes = estudiantes.order_by('usuario__last_name', 'usuario__first_name')
    
    # Paginación
    paginator = Paginator(estudiantes, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'query': query,
        'estado_filter': estado_filter,
        'estado_choices': Estudiante.ESTADO_CHOICES,
    }
    return render(request, 'core/estudiante_list.html', context)


@login_required
def estudiante_detail(request, pk):
    """Detalle de un estudiante"""
    estudiante = get_object_or_404(Estudiante, pk=pk)
    inscripciones = estudiante.inscripciones.select_related('curso').all()
    
    context = {
        'estudiante': estudiante,
        'inscripciones': inscripciones,
    }
    return render(request, 'core/estudiante_detail.html', context)


@login_required
def estudiante_create(request):
    """Crear nuevo estudiante"""
    if request.method == 'POST':
        form = EstudianteForm(request.POST, request=request)
        if form.is_valid():
            try:
                estudiante = form.save()
                messages.success(request, f'Estudiante {estudiante.nombre_completo} creado exitosamente. Se ha enviado un correo electrónico a {estudiante.usuario.email} con instrucciones para configurar la contraseña.')
                return redirect('estudiante_detail', pk=estudiante.pk)
            except Exception as e:
                messages.error(request, f'Error al crear el estudiante: {str(e)}')
        else:
            messages.error(request, 'Por favor corrige los errores en el formulario.')
    else:
        form = EstudianteForm(request=request)
    
    context = {'form': form, 'action': 'Crear'}
    return render(request, 'core/estudiante_form.html', context)


@login_required
def estudiante_update(request, pk):
    """Actualizar estudiante existente"""
    estudiante = get_object_or_404(Estudiante, pk=pk)
    
    if request.method == 'POST':
        form = EstudianteForm(request.POST, instance=estudiante, user_instance=estudiante.usuario, request=request)
        if form.is_valid():
            try:
                estudiante = form.save()
                messages.success(request, f'Estudiante {estudiante.nombre_completo} actualizado exitosamente.')
                return redirect('estudiante_detail', pk=estudiante.pk)
            except Exception as e:
                messages.error(request, f'Error al actualizar el estudiante: {str(e)}')
        else:
            messages.error(request, 'Por favor corrige los errores en el formulario.')
    else:
        form = EstudianteForm(instance=estudiante, user_instance=estudiante.usuario, request=request)
    
    context = {'form': form, 'estudiante': estudiante, 'action': 'Actualizar'}
    return render(request, 'core/estudiante_form.html', context)


@login_required
def estudiante_delete(request, pk):
    """Eliminar estudiante y su usuario asociado"""
    estudiante = get_object_or_404(Estudiante, pk=pk)
    
    if request.method == 'POST':
        nombre = estudiante.nombre_completo
        user = estudiante.usuario
        
        try:
            with transaction.atomic():
                # Eliminar el estudiante (esto eliminará las relaciones FK automáticamente)
                estudiante.delete()
                # Eliminar el usuario asociado
                if user:
                    user.delete()
            
            messages.success(request, f'Estudiante {nombre} y su cuenta de usuario eliminados exitosamente.')
        except Exception as e:
            messages.error(request, f'Error al eliminar el estudiante: {str(e)}')
        
        return redirect('estudiante_list')
    
    # Obtener información adicional para mostrar en la confirmación
    inscripciones_activas = estudiante.inscripciones.filter(estado='activa').count()
    
    context = {
        'estudiante': estudiante,
        'inscripciones_activas': inscripciones_activas,
    }
    return render(request, 'core/estudiante_confirm_delete.html', context)


# -------------------------
# Vistas para Posts
# -------------------------
@login_required
def posts_list(request):
    """
    Lista de posts: muestra título, contenido, autor y hora de publicación.
    Paginación incluida (10 por página).
    """
    posts_qs = Post.objects.select_related('author').all()
    paginator = Paginator(posts_qs, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    return render(request, 'core/posts_list.html', {'page_obj': page_obj, 'posts': page_obj.object_list})


@login_required
def post_create(request):
    """Crear un nuevo post; el autor será request.user"""
    if request.method == 'POST':
        form = PostForm(request.POST)
        if form.is_valid():
            post = form.save(commit=False)
            post.author = request.user
            post.save()
            messages.success(request, 'Post creado correctamente.')
            return redirect('posts_list')
        else:
            messages.error(request, 'Por favor corrige los errores en el formulario.')
    else:
        form = PostForm()
    return render(request, 'core/post_form.html', {'form': form})


@login_required
def post_delete(request, pk):
    """
    Eliminar un post.
    Solo puede eliminarlo el autor o un staff (is_staff).
    """
    post = get_object_or_404(Post, pk=pk)
    if not (request.user == post.author or request.user.is_staff):
        return HttpResponseForbidden("No tienes permiso para eliminar este post.")
    if request.method == 'POST':
        post.delete()
        messages.success(request, 'Post eliminado.')
        return redirect('posts_list')
    # Mostrar confirmación (opcional)
    return render(request, 'core/post_confirm_delete.html', {'post': post})
