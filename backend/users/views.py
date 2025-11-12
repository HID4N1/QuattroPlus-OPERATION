from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from django.db import models
from .models import CustomUser, PointOfSale
from .serializers import CustomUserSerializer, PointOfSaleSerializer
from .permessions import IsAdmin, IsSupervisor


class UserViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing users with role-based access.
    Admins can manage all, supervisors can manage their agents.
    """
    serializer_class = CustomUserSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """
        Filter queryset based on user's role.
        """
        user = self.request.user
        if user.role == 'ADMIN':
            return CustomUser.objects.all()
        elif user.role == 'SUPERVISOR':
            # Supervisors see their agents and themselves
            return CustomUser.objects.filter(
                models.Q(role='AGENT', supervisor=user) | models.Q(id=user.id)
            )
        return CustomUser.objects.none()

    def get_permissions(self):
        """
        Set permissions for create/update/delete actions based on user role.
        Only admins can create/update/delete users.
        """
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            self.permission_classes = [IsAuthenticated, IsAdmin]
        return super().get_permissions()

    def perform_create(self, serializer):
        """
        Automatically set role and supervisor when creating users.
        Only admins can create users now.
        """
        user = self.request.user
        if user.role == 'SUPERVISOR':
            # Supervisors no longer create agents; admin handles all assignments
            from rest_framework import serializers
            raise serializers.ValidationError("Supervisors cannot create users. Only admins can assign agents to supervisors and POS to agents.")
        else:
            serializer.save()

    def perform_destroy(self, instance):
        """
        Handle POS deactivation when deleting an agent.
        """
        serializer = self.get_serializer(instance)
        serializer.delete(instance)

    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated, IsAdmin])
    def supervisors(self, request):
        """
        List all supervisors (admin only).
        """
        supervisors = CustomUser.objects.filter(role='SUPERVISOR').annotate(
            agents_count=models.Count('agents')
        )
        serializer = self.get_serializer(supervisors, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], permission_classes=[IsAuthenticated])
    def agents(self, request):
        """
        List agents based on user role.
        Admins and supervisors see agents.
        """
        user = request.user
        if user.role == 'ADMIN':
            agents = CustomUser.objects.filter(role='AGENT')
        elif user.role == 'SUPERVISOR':
            agents = CustomUser.objects.filter(role='AGENT', supervisor=user)
        else:
            return Response({"detail": "Not authorized."}, status=status.HTTP_403_FORBIDDEN)
        serializer = self.get_serializer(agents, many=True)
        return Response(serializer.data)


class PointOfSaleViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing Points of Sale.
    Admins can manage all, supervisors can view POS assigned to their agents.
    """
    serializer_class = PointOfSaleSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        """
        Filter queryset based on user's role.
        """
        user = self.request.user
        if user.role == 'ADMIN':
            return PointOfSale.objects.all()
        elif user.role == 'SUPERVISOR':
            # Supervisors see POS assigned to their agents
            return PointOfSale.objects.filter(agents__supervisor=user).distinct()
        elif user.role == 'AGENT':
            # Agents see their own POS
            return PointOfSale.objects.filter(agents=user).distinct()
        return PointOfSale.objects.none()

    def get_permissions(self):
        """
        Set permissions for create/update/delete actions based on user role.
        Only admins can modify POS.
        """
        if self.action in ['create', 'update', 'partial_update', 'destroy']:
            self.permission_classes = [IsAuthenticated, IsAdmin]
        else:
            self.permission_classes = [IsAuthenticated]
        return super().get_permissions()
