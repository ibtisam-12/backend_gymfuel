from .base import *

DEBUG = True

# React Native dev clients (emulator, simulator, physical device on LAN)
CORS_ALLOW_ALL_ORIGINS = True

INSTALLED_APPS += ['django_extensions']

# Show emails in console during dev
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
