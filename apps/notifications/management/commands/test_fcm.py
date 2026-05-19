"""
Django management command to test FCM (Firebase Cloud Messaging) setup.

Usage:
    python manage.py test_fcm
    python manage.py test_fcm --user-email user@example.com
    python manage.py test_fcm --user-id 1
"""

from django.core.management.base import BaseCommand, CommandError
from django.contrib.auth import get_user_model
from apps.notifications.services import PushNotificationService
from apps.notifications.models import DeviceToken
import firebase_admin

User = get_user_model()


class Command(BaseCommand):
    help = 'Test Firebase Cloud Messaging (FCM) setup and send test notifications'

    def add_arguments(self, parser):
        parser.add_argument(
            '--user-email',
            type=str,
            help='Email of the user to send test notification to',
        )
        parser.add_argument(
            '--user-id',
            type=int,
            help='ID of the user to send test notification to',
        )
        parser.add_argument(
            '--check-only',
            action='store_true',
            help='Only check FCM configuration without sending notifications',
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('=' * 70))
        self.stdout.write(self.style.SUCCESS('FCM (Firebase Cloud Messaging) Test'))
        self.stdout.write(self.style.SUCCESS('=' * 70))
        self.stdout.write('')

        # Step 1: Check Firebase initialization
        self.stdout.write(self.style.WARNING('Step 1: Checking Firebase Admin SDK...'))
        try:
            if firebase_admin._apps:
                self.stdout.write(self.style.SUCCESS('✓ Firebase Admin SDK is already initialized'))
            else:
                self.stdout.write(self.style.WARNING('  Firebase not yet initialized, will initialize on first use'))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'✗ Firebase check failed: {e}'))
            return

        # Step 2: Check credentials file
        self.stdout.write('')
        self.stdout.write(self.style.WARNING('Step 2: Checking credentials file...'))
        from django.conf import settings
        import os
        
        creds_path = settings.FIREBASE_CREDENTIALS_PATH
        if not os.path.isabs(creds_path):
            creds_path = os.path.join(settings.BASE_DIR, creds_path)
        
        if os.path.exists(creds_path):
            self.stdout.write(self.style.SUCCESS(f'✓ Credentials file found: {creds_path}'))
        else:
            self.stdout.write(self.style.ERROR(f'✗ Credentials file NOT found: {creds_path}'))
            self.stdout.write(self.style.ERROR('  Please ensure firebase_credentials.json exists'))
            return

        # Step 3: Check registered devices
        self.stdout.write('')
        self.stdout.write(self.style.WARNING('Step 3: Checking registered devices...'))
        total_tokens = DeviceToken.objects.count()
        active_tokens = DeviceToken.objects.filter(is_active=True).count()
        
        self.stdout.write(f'  Total device tokens: {total_tokens}')
        self.stdout.write(f'  Active device tokens: {active_tokens}')
        
        if active_tokens == 0:
            self.stdout.write(self.style.WARNING('  ⚠ No active device tokens found'))
            self.stdout.write(self.style.WARNING('  Users need to log in to the mobile app to register their devices'))

        if options['check_only']:
            self.stdout.write('')
            self.stdout.write(self.style.SUCCESS('Configuration check complete!'))
            return

        # Step 4: Send test notification
        if not options['user_email'] and not options['user_id']:
            self.stdout.write('')
            self.stdout.write(self.style.WARNING('No user specified. Use --user-email or --user-id to send test notification'))
            self.stdout.write(self.style.SUCCESS('Configuration check complete!'))
            return

        self.stdout.write('')
        self.stdout.write(self.style.WARNING('Step 4: Sending test notification...'))

        # Get user
        try:
            if options['user_email']:
                user = User.objects.get(email=options['user_email'])
            else:
                user = User.objects.get(id=options['user_id'])
            
            self.stdout.write(f'  Target user: {user.email} (ID: {user.id})')
        except User.DoesNotExist:
            raise CommandError('User not found')

        # Check user's tokens
        user_tokens = DeviceToken.objects.filter(user=user, is_active=True)
        if not user_tokens.exists():
            self.stdout.write(self.style.ERROR(f'✗ No active tokens for user {user.email}'))
            self.stdout.write(self.style.ERROR('  User needs to log in to the mobile app first'))
            return

        self.stdout.write(f'  User has {user_tokens.count()} active token(s)')

        # Send notification
        try:
            result = PushNotificationService.send_to_user(
                user=user,
                title='🔔 FCM Test Notification',
                body='This is a test notification from GymFuel backend. If you see this, FCM is working!',
                data={
                    'type': 'test',
                    'source': 'management_command',
                }
            )
            
            self.stdout.write('')
            if result['success']:
                self.stdout.write(self.style.SUCCESS(f'✓ {result["message"]}'))
                self.stdout.write(f'  Sent: {result["sent"]}')
                self.stdout.write(f'  Failed: {result["failed"]}')
                self.stdout.write(f'  Total: {result["total"]}')
            else:
                self.stdout.write(self.style.ERROR(f'✗ {result["message"]}'))
                
        except Exception as e:
            self.stdout.write(self.style.ERROR(f'✗ Failed to send notification: {e}'))
            import traceback
            self.stdout.write(self.style.ERROR(traceback.format_exc()))
            return

        self.stdout.write('')
        self.stdout.write(self.style.SUCCESS('=' * 70))
        self.stdout.write(self.style.SUCCESS('FCM test complete!'))
        self.stdout.write(self.style.SUCCESS('=' * 70))
