"""
Django management command to list all FCM device tokens.

Usage:
    python manage.py list_fcm_tokens
    python manage.py list_fcm_tokens --active-only
    python manage.py list_fcm_tokens --user-email user@example.com
"""

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from apps.notifications.models import DeviceToken

User = get_user_model()


class Command(BaseCommand):
    help = 'List all FCM device tokens registered in the system'

    def add_arguments(self, parser):
        parser.add_argument(
            '--active-only',
            action='store_true',
            help='Show only active tokens',
        )
        parser.add_argument(
            '--user-email',
            type=str,
            help='Filter by user email',
        )
        parser.add_argument(
            '--user-id',
            type=int,
            help='Filter by user ID',
        )

    def handle(self, *args, **options):
        queryset = DeviceToken.objects.all()

        # Apply filters
        if options['active_only']:
            queryset = queryset.filter(is_active=True)

        if options['user_email']:
            queryset = queryset.filter(user__email=options['user_email'])

        if options['user_id']:
            queryset = queryset.filter(user__id=options['user_id'])

        queryset = queryset.select_related('user').order_by('-updated_at')

        # Display results
        self.stdout.write(self.style.SUCCESS('=' * 100))
        self.stdout.write(self.style.SUCCESS('FCM Device Tokens'))
        self.stdout.write(self.style.SUCCESS('=' * 100))
        self.stdout.write('')

        if not queryset.exists():
            self.stdout.write(self.style.WARNING('No tokens found matching the criteria'))
            return

        self.stdout.write(f'Total tokens: {queryset.count()}')
        self.stdout.write('')

        for token in queryset:
            status_icon = '✓' if token.is_active else '✗'
            status_color = self.style.SUCCESS if token.is_active else self.style.ERROR
            
            self.stdout.write(status_color(f'{status_icon} Token ID: {token.id}'))
            self.stdout.write(f'  User: {token.user.email} (ID: {token.user.id})')
            self.stdout.write(f'  Platform: {token.platform}')
            self.stdout.write(f'  Complete Token: {token.token}')
            self.stdout.write(f'  Active: {token.is_active}')
            self.stdout.write(f'  Created: {token.created_at}')
            self.stdout.write(f'  Updated: {token.updated_at}')
            self.stdout.write('')

        self.stdout.write(self.style.SUCCESS('=' * 100))
