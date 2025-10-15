from rest_framework import serializers
from .models import CustomUser, PointOfSale


class PointOfSaleSerializer(serializers.ModelSerializer):
    """
    Serializer for PointOfSale model.
    """
    class Meta:
        model = PointOfSale
        fields = '__all__'


class CustomUserSerializer(serializers.ModelSerializer):
    """
    Serializer for CustomUser model with role-based validation.
    Ensures supervisors can only create agents, admins can create supervisors/agents.
    """
    point_of_sale = PointOfSaleSerializer(read_only=True)
    point_of_sale_name = serializers.CharField(source='point_of_sale.name', read_only=True)
    supervisor = serializers.PrimaryKeyRelatedField(queryset=CustomUser.objects.filter(role='SUPERVISOR'), required=False, allow_null=True)
    supervisor_name = serializers.CharField(source='supervisor.username', read_only=True)

    class Meta:
        model = CustomUser
        fields = ('id', 'username', 'email', 'first_name', 'last_name', 'role', 'phone_number', 'point_of_sale', 'point_of_sale_name', 'supervisor', 'supervisor_name', 'is_active', 'password')
        extra_kwargs = {
            'password': {'write_only': True}
        }

    def create(self, validated_data):
        """
        Create a new user with hashed password.
        """
        user = CustomUser.objects.create_user(**validated_data)
        return user

    def update(self, instance, validated_data):
        """
        Update user instance, handling password securely.
        """
        password = validated_data.pop('password', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if password:
            instance.set_password(password)
        instance.save()
        return instance

    def validate_supervisor(self, value):
        """
        Ensure supervisor is a valid SUPERVISOR role user.
        """
        if value and value.role != 'SUPERVISOR':
            raise serializers.ValidationError("Supervisor must be a user with SUPERVISOR role.")
        return value

    def validate_role(self, value):
        """
        Validate role assignment based on current user's role.
        Supervisors can only create agents, admins can create supervisors/agents.
        """
        request = self.context.get('request')
        if request and request.user.role == 'SUPERVISOR':
            if value != 'AGENT':
                raise serializers.ValidationError("Supervisors can only create agents.")
        elif request and request.user.role == 'ADMIN':
            if value not in ['SUPERVISOR', 'AGENT']:
                raise serializers.ValidationError("Admins can create supervisors and agents.")
        return value
