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
    point_of_sale = serializers.PrimaryKeyRelatedField(queryset=PointOfSale.objects.all(), required=False, allow_null=True)
    point_of_sale_name = serializers.CharField(source='point_of_sale.name', read_only=True)
    supervisor = serializers.PrimaryKeyRelatedField(queryset=CustomUser.objects.filter(role='SUPERVISOR'), required=False, allow_null=True)
    supervisor_name = serializers.CharField(source='supervisor.username', read_only=True)
    supervised_pos = serializers.PrimaryKeyRelatedField(queryset=PointOfSale.objects.all(), many=True, required=False)
    supervised_pos_names = serializers.SerializerMethodField(read_only=True)
    agents = serializers.PrimaryKeyRelatedField(queryset=CustomUser.objects.filter(role='AGENT'), many=True, required=False)
    agents_list = serializers.SerializerMethodField(read_only=True)
    agents_count = serializers.IntegerField(read_only=True)
    plain_password = serializers.CharField(read_only=True)

    class Meta:
        model = CustomUser
        fields = ('id', 'username', 'email', 'first_name', 'last_name', 'role', 'phone_number', 'point_of_sale', 'point_of_sale_name', 'supervisor', 'supervisor_name', 'supervised_pos', 'supervised_pos_names', 'agents', 'agents_list', 'agents_count', 'is_active', 'password', 'plain_password')

    def get_agents_list(self, obj):
        return [{'id': a.id, 'username': a.username} for a in obj.agents.all()]

    def get_supervised_pos_names(self, obj):
        return [pos.name for pos in obj.supervised_pos.all()]
        extra_kwargs = {
            'password': {'write_only': True, 'required': False, 'allow_blank': True},
            'email': {'required': False}
        }

    def create(self, validated_data):
        """
        Create a new user with hashed password and store plain password.
        """
        agents = validated_data.pop('agents', [])
        supervised_pos = validated_data.pop('supervised_pos', [])
        plain_password = validated_data.get('password')
        user = CustomUser.objects.create_user(**validated_data)
        if plain_password:
            user.plain_password = plain_password
            user.save()
        if agents:
            user.agents.set(agents)
        if supervised_pos:
            user.supervised_pos.set(supervised_pos)
        return user

    def update(self, instance, validated_data):
        """
        Update user instance, handling password securely and storing plain password.
        """
        agents = validated_data.pop('agents', None)
        supervised_pos = validated_data.pop('supervised_pos', None)
        password = validated_data.pop('password', None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if password is not None:
            instance.set_password(password)
            instance.plain_password = password  # Store plain password for display
        if agents is not None:
            instance.agents.set(agents)
        if supervised_pos is not None:
            instance.supervised_pos.set(supervised_pos)
        instance.save()
        return instance

    def validate_supervisor(self, value):
        """
        Ensure supervisor is a valid SUPERVISOR role user.
        Also ensure that SUPERVISOR and ADMIN roles cannot have a supervisor.
        """
        if value and value.role != 'SUPERVISOR':
            raise serializers.ValidationError("Supervisor must be a user with SUPERVISOR role.")
        return value

    def validate(self, data):
        """
        Validate that SUPERVISOR and ADMIN roles cannot have a supervisor.
        """
        role = data.get('role')
        supervisor = data.get('supervisor')
        if role in ['SUPERVISOR', 'ADMIN'] and supervisor is not None:
            raise serializers.ValidationError("Supervisors and Admins cannot have a supervisor.")
        # Validate email uniqueness
        email = data.get('email')
        if email:
            if self.instance and self.instance.email == email:
                pass  # Email unchanged, allow
            elif CustomUser.objects.filter(email=email).exists():
                raise serializers.ValidationError("A user with this email already exists.")
        return data



    def validate_role(self, value):
        """
        Validate role assignment based on current user's role.
        Supervisors can only create agents, admins can create supervisors/agents.
        """
        request = self.context.get('request')
        if request and hasattr(request.user, 'role'):
            if request.user.role == 'SUPERVISOR':
                if value != 'AGENT':
                    raise serializers.ValidationError("Supervisors can only create agents.")
            elif request.user.role == 'ADMIN':
                if value not in ['SUPERVISOR', 'AGENT']:
                    raise serializers.ValidationError("Admins can create supervisors and agents.")
        return value
