"""
Utility functions for the core app
"""
import secrets
import string
from django.contrib.auth.tokens import default_token_generator
from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode
from django.conf import settings
from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

def generate_secure_password(length=12):
    """
    Generate a secure random password with letters, digits, and some special characters.
    
    Args:
        length (int): Length of the password to generate (default: 12)
    
    Returns:
        str: A secure random password
    """
    # Define character set: letters, digits, and safe special characters
    alphabet = string.ascii_letters + string.digits + "!@#$%&*"
    
    # Ensure password has at least one character from each type
    password = [
        secrets.choice(string.ascii_lowercase),
        secrets.choice(string.ascii_uppercase),
        secrets.choice(string.digits),
        secrets.choice("!@#$%&*")
    ]
    
    # Fill remaining length with random characters
    for _ in range(length - 4):
        password.append(secrets.choice(alphabet))
    
    # Shuffle the password characters to avoid predictable patterns
    secrets.SystemRandom().shuffle(password)
    
    return ''.join(password)


def send_password_reset_email(user, request=None):
    """
    Send a password reset email to the user.
    
    Args:
        user (User): The Django User instance
        request: HTTP request object (optional, for building absolute URLs)
    
    Returns:
        bool: True if email was sent successfully, False otherwise
    """
    try:
        # Generate password reset token
        token = default_token_generator.make_token(user)
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        
        # Prepare email context
        context = {
            'user': user,
            'uid': uid,
            'token': token,
            'protocol': 'https' if request and request.is_secure() else 'http',
            'domain': request.get_host() if request else 'localhost:5000',
        }
        
        # Email subject and body
        subject = 'Configuración de contraseña - SENA Club'
        message = render_to_string('registration/password_reset_email.txt', context)
        html_message = render_to_string('registration/password_reset_email.html', context)
        
        # Send email
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[user.email],
            html_message=html_message,
            fail_silently=False,
        )
        
        return True
    except Exception as e:
        print(f"Error sending password reset email: {e}")
        return False
    

