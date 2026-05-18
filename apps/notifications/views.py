from rest_framework import serializers, generics, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from .models import DeviceToken


class DeviceTokenSerializer(serializers.ModelSerializer):
    class Meta:
        model  = DeviceToken
        fields = ('id', 'token', 'platform', 'is_active', 'created_at')
        read_only_fields = ('id', 'is_active', 'created_at')

    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        obj, _ = DeviceToken.objects.update_or_create(
            token    = validated_data['token'],
            defaults = {
                'user':      validated_data['user'],
                'platform':  validated_data['platform'],
                'is_active': True,
            }
        )
        return obj


class RegisterDeviceView(generics.CreateAPIView):
    """POST /api/v1/notifications/device/register/"""
    serializer_class   = DeviceTokenSerializer
    permission_classes = [IsAuthenticated]


class DeregisterDeviceView(APIView):
    """DELETE /api/v1/notifications/device/deregister/"""
    permission_classes = [IsAuthenticated]

    def delete(self, request):
        token = request.data.get('token')
        if not token:
            return Response({'detail': 'token is required.'}, status=status.HTTP_400_BAD_REQUEST)
        DeviceToken.objects.filter(user=request.user, token=token).update(is_active=False)
        return Response({'detail': 'Device deregistered.'})
