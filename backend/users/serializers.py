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
    supervised_pos = serializers.SerializerMethodField(read_only=True)  # Now computed from agents' POS
    supervised_pos_names = serializers.SerializerMethodField(read_only=True)
    agents = serializers.PrimaryKeyRelatedField(queryset=CustomUser.objects.filter(role='AGENT'), many=True, required=False)
    agents_list = serializers.SerializerMethodField(read_only=True)
    agents_count = serializers.IntegerField(read_only=True)
    plain_password = serializers.CharField(read_only=True)

    class Meta:
        model = CustomUser
        fields = ('id', 'username', 'email', 'first_name', 'last_name', 'role', 'phone_number', 'point_of_sale', 'point_of_sale_name', 'supervisor', 'supervisor_name', 'supervised_pos', 'supervised_pos_names', 'agents', 'agents_list', 'agents_count', 'is_active', 'password', 'plain_password')
        extra_kwargs = {
            'password': {'write_only': True, 'required': False, 'allow_blank': True},
            'email': {'required': False}
        }

    def get_agents_list(self, obj):
        return [{'id': a.id, 'username': a.username} for a in obj.agents.all()]

    def get_supervised_pos_names(self, obj):
        if obj.role == 'SUPERVISOR':
            # Get unique POS from agents under this supervisor
            pos_ids = obj.agents.values_list('point_of_sale', flat=True).distinct()
            return [PointOfSale.objects.get(id=pos_id).name for pos_id in pos_ids if pos_id]
        return []

    def get_supervised_pos(self, obj):
        if obj.role == 'SUPERVISOR':
            # Get unique POS from agents under this supervisor
            pos_ids = obj.agents.values_list('point_of_sale', flat=True).distinct()
            return [pos_id for pos_id in pos_ids if pos_id]
        return []

    def create(self, validated_data):
        """
        Create a new user with hashed password and store plain password.
        Set POS to active if assigning to an AGENT.
        """
        agents = validated_data.pop('agents', [])
        plain_password = validated_data.get('password')
        point_of_sale = validated_data.get('point_of_sale')
        user = CustomUser.objects.create_user(**validated_data)
        if plain_password:
            user.plain_password = plain_password
            user.save()
        if agents:
            user.agents.set(agents)
        # Set POS to active if assigning to an AGENT
        if point_of_sale and user.role == 'AGENT':
            point_of_sale.active = True
            point_of_sale.save()
        # If no point_of_sale assigned and role is AGENT, ensure no activation
        elif not point_of_sale and user.role == 'AGENT':
            pass  # No action needed
        return user

    def delete(self, instance):
        """
        Handle POS deactivation when deleting an agent.
        """
        old_point_of_sale = instance.point_of_sale
        instance.delete()
        # If old POS exists and no agents left, deactivate
        if old_point_of_sale and not old_point_of_sale.agents.exists():
            old_point_of_sale.active = False
            old_point_of_sale.save()

    def update(self, instance, validated_data):
        """
        Update user instance, handling password securely and storing plain password.
        Set POS to active if assigning to an AGENT, inactive if no agents left.
        """
        agents = validated_data.pop('agents', None)
        password = validated_data.pop('password', None)
        point_of_sale = validated_data.get('point_of_sale')
        old_point_of_sale = instance.point_of_sale

        # Normalize phone_number: convert empty string to None
        if 'phone_number' in validated_data and validated_data['phone_number'] == '':
            validated_data['phone_number'] = None

        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        if password is not None and password != '':
            instance.set_password(password)
            instance.plain_password = password  # Store plain password for display

        if agents is not None:
            instance.agents.set(agents)

        instance.save()

        # Handle POS activation/deactivation
        if instance.role == 'AGENT':
            # If assigning new POS, activate it
            if point_of_sale:
                point_of_sale.active = True
                point_of_sale.save()
            # If old POS exists and no agents left, deactivate
            if old_point_of_sale and not old_point_of_sale.agents.exists():
                old_point_of_sale.active = False
                old_point_of_sale.save()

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
        Normalize phone_number and validate email uniqueness.
        """
        # Normalize phone_number: convert empty string to None
        if 'phone_number' in data and data['phone_number'] == '':
            data['phone_number'] = None
        
        # Validate phone_number uniqueness
        phone_number = data.get('phone_number')
        if phone_number:
            phone_query = CustomUser.objects.filter(phone_number=phone_number)
            if self.instance:
                phone_query = phone_query.exclude(id=self.instance.id)
            if phone_query.exists():
                raise serializers.ValidationError({"phone_number": "A user with this phone number already exists."})
        
        role = data.get('role', self.instance.role if self.instance else None)
        supervisor = data.get('supervisor')
        
        if role in ['SUPERVISOR', 'ADMIN'] and supervisor is not None:
            raise serializers.ValidationError({"supervisor": "Supervisors and Admins cannot have a supervisor."})
        
        # Validate email uniqueness
        email = data.get('email')
        if email:
            email_query = CustomUser.objects.filter(email=email)
            if self.instance:
                email_query = email_query.exclude(id=self.instance.id)
            if email_query.exists():
                raise serializers.ValidationError({"email": "A user with this email already exists."})
        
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
