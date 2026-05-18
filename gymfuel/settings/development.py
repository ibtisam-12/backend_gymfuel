from .base import *

DEBUG = True

INSTALLED_APPS += ['django_extensions']

# Show emails in console during dev
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
