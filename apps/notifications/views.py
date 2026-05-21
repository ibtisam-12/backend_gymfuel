import logging
from rest_framework import serializers, generics, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView
from django.conf import settings
import os

from .models import DeviceToken
from .services import PushNotificationService

logger = logging.getLogger(__name__)


class DeviceTokenSerializer(serializers.ModelSerializer):
    class Meta:
        model  = DeviceToken
        fields = ('id', 'token', 'platform', 'is_active', 'created_at', 'updated_at')
        read_only_fields = ('id', 'is_active', 'created_at', 'updated_at')
        extra_kwargs = {
            'token': {'validators': []},
        }

    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        obj, created = DeviceToken.objects.update_or_create(
            token    = validated_data['token'],
            defaults = {
                'user':      validated_data['user'],
                'platform':  validated_data['platform'],
                'is_active': True,
            }
        )
        action = 'created' if created else 'updated'
        logger.info(f'FCM token {action} for user {obj.user.email} on {obj.platform}')
        logger.info(f'Complete FCM Token: {obj.token}')
        return obj


class RegisterDeviceView(generics.CreateAPIView):
    """
    POST /api/v1/notifications/device/register/
    
    Register or update an FCM device token for the authenticated user.
    The token is generated on the client side using Firebase SDK.
    """
    serializer_class   = DeviceTokenSerializer
    permission_classes = [IsAuthenticated]

    def create(self, request, *args, **kwargs):
        response = super().create(request, *args, **kwargs)
        return Response({
            'success': True,
            'message': 'Device token registered successfully',
            'data': response.data
        }, status=response.status_code)


class DeregisterDeviceView(APIView):
    """
    DELETE /api/v1/notifications/device/deregister/
    
    Deactivate an FCM device token for the authenticated user.
    """
    permission_classes = [IsAuthenticated]

    def delete(self, request):
        token = request.data.get('token')
        if not token:
            return Response({
                'success': False,
                'error': 'token is required.'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        updated = DeviceToken.objects.filter(user=request.user, token=token).update(is_active=False)
        
        if updated:
            logger.info(f'FCM token deregistered for user {request.user.email}')
            return Response({
                'success': True,
                'message': 'Device deregistered successfully.'
            })
        else:
            return Response({
                'success': False,
                'error': 'Token not found.'
            }, status=status.HTTP_404_NOT_FOUND)


class FCMHealthCheckView(APIView):
    """
    GET /api/v1/notifications/health/
    
    Check FCM backend configuration and Firebase Admin SDK status.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        health_status = {
            'firebase_configured': False,
            'credentials_file_exists': False,
            'credentials_path': settings.FIREBASE_CREDENTIALS_PATH,
            'user_tokens_count': 0,
            'active_tokens_count': 0,
        }

        # Check if credentials file exists
        creds_path = settings.FIREBASE_CREDENTIALS_PATH
        if not os.path.isabs(creds_path):
            creds_path = os.path.join(settings.BASE_DIR, creds_path)
        
        health_status['credentials_file_exists'] = os.path.exists(creds_path)
        health_status['resolved_credentials_path'] = creds_path

        # Check Firebase initialization with timeout protection
        try:
            import firebase_admin
            if firebase_admin._apps:
                health_status['firebase_configured'] = True
        except ImportError:
            health_status['firebase_error'] = 'firebase-admin package not installed'
        except Exception as e:
            health_status['firebase_error'] = str(e)

        # Get user's token count
        try:
            user_tokens = DeviceToken.objects.filter(user=request.user)
            health_status['user_tokens_count'] = user_tokens.count()
            health_status['active_tokens_count'] = user_tokens.filter(is_active=True).count()
        except Exception as e:
            health_status['token_query_error'] = str(e)

        # Overall health
        health_status['healthy'] = (
            health_status['firebase_configured'] and 
            health_status['credentials_file_exists']
        )

        return Response({
            'success': True,
            'data': health_status
        })


class SendTestNotificationView(APIView):
    """
    POST /api/v1/notifications/test/
    
    Send a test push notification to the authenticated user's registered devices.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        title = request.data.get('title', '🔔 Test Notification')
        body = request.data.get('body', 'This is a test notification from GymFuel backend!')
        
        try:
            PushNotificationService.send_to_user(
                user=request.user,
                title=title,
                body=body,
                data={'type': 'test', 'timestamp': str(os.times())}
            )
            
            active_tokens = DeviceToken.objects.filter(
                user=request.user, 
                is_active=True
            ).count()
            
            return Response({
                'success': True,
                'message': f'Test notification sent to {active_tokens} device(s)',
                'tokens_count': active_tokens
            })
        except Exception as e:
            logger.exception('Failed to send test notification')
            return Response({
                'success': False,
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class ListUserTokensView(APIView):
    """
    GET /api/v1/notifications/tokens/
    
    List all FCM tokens registered for the authenticated user.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        tokens = DeviceToken.objects.filter(user=request.user).order_by('-updated_at')
        serializer = DeviceTokenSerializer(tokens, many=True)
        
        return Response({
            'success': True,
            'count': tokens.count(),
            'data': serializer.data
        })
