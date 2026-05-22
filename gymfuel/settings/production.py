from .base import *
import dj_database_url
from urllib.parse import urlparse

DEBUG = False

# Security Settings
SECURE_BROWSER_XSS_FILTER = True
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = 'DENY'
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

# Prevent SSL redirect loops behind Render's reverse proxy load balancers
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

# Host Security & Render Domains
render_hosts = [
    config('RENDER_EXTERNAL_HOSTNAME', default=''),
    urlparse(config('RENDER_EXTERNAL_URL', default='')).netloc,
    '.onrender.com',
]
for host in render_hosts:
    if host and host not in ALLOWED_HOSTS:
        ALLOWED_HOSTS.append(host)

# Database Configuration (Postgres on Render)
if config('DATABASE_URL', default=''):
    DATABASES['default'] = dj_database_url.config(
        conn_max_age=600,
        conn_health_checks=True,
        ssl_require=True
    )

# Static Files Serving (WhiteNoise Compression & Caching)
STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'

# Disable heavy local RAG on Render unless explicitly enabled after Chroma seeding.
AI_ENABLE_RAG = config('AI_ENABLE_RAG', default=False, cast=bool)
