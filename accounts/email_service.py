from smtplib import SMTPException

from django.conf import settings
from django.core.mail import send_mail
from django.core.mail.message import BadHeaderError


class RegistrationEmailError(Exception):
    pass


def send_registration_email(user):
    if user.role == user.Role.INSTRUCTOR:
        status_message = (
            'Your instructor account is awaiting administrator approval. '
            'We will notify you when it is approved.'
        )
    elif user.is_admin_user:
        status_message = 'Your administrator account is ready to use.'
    else:
        status_message = 'Your student account is ready. Sign in to start learning.'

    subject = 'Welcome to EduSphere'
    message = (
        f'Hello {user.get_full_name() or user.username},\n\n'
        f'{status_message}\n\n'
        'Thank you for joining EduSphere.'
    )
    try:
        sent_count = send_mail(
            subject,
            message,
            settings.DEFAULT_FROM_EMAIL,
            [user.email],
            fail_silently=False,
        )
    except (OSError, SMTPException, BadHeaderError) as exc:
        raise RegistrationEmailError(
            'Your account was created, but the confirmation email could not be sent. '
            'Please contact the administrator.'
        ) from exc

    if sent_count != 1:
        raise RegistrationEmailError(
            'Your account was created, but the confirmation email was not accepted '
            'by the configured email backend.'
        )
