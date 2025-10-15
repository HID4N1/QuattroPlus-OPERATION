from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken

User = get_user_model()


class UserModelTest(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='admin',
            email='admin@test.com',
            password='admin123',
            role='ADMIN',
            phone_number='1234567890'
        )
        self.supervisor = User.objects.create_user(
            username='supervisor',
            email='supervisor@test.com',
            password='sup123',
            role='SUPERVISOR',
            phone_number='0987654321'
        )
        self.agent = User.objects.create_user(
            username='agent',
            email='agent@test.com',
            password='agent123',
            role='AGENT',
            phone_number='1122334455',
            supervisor=self.supervisor
        )

    def test_user_creation(self):
        self.assertEqual(self.admin.role, 'ADMIN')
        self.assertEqual(self.supervisor.role, 'SUPERVISOR')
        self.assertEqual(self.agent.role, 'AGENT')
        self.assertEqual(self.agent.supervisor, self.supervisor)

    def test_user_str(self):
        self.assertEqual(str(self.admin), 'admin (Admin)')
        self.assertEqual(str(self.supervisor), 'supervisor (Supervisor)')
        self.assertEqual(str(self.agent), 'agent (Agent)')


class AuthAPITest(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='admin',
            email='admin@test.com',
            password='admin123',
            role='ADMIN',
            phone_number='1234567890'
        )
        self.supervisor = User.objects.create_user(
            username='supervisor',
            email='supervisor@test.com',
            password='sup123',
            role='SUPERVISOR',
            phone_number='0987654321'
        )
        self.agent = User.objects.create_user(
            username='agent',
            email='agent@test.com',
            password='agent123',
            role='AGENT',
            phone_number='1122334455',
            supervisor=self.supervisor
        )

    def test_login(self):
        url = reverse('user-token-obtain-pair')
        data = {'username': 'admin', 'password': 'admin123'}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)

    def test_refresh_token(self):
        refresh = RefreshToken.for_user(self.admin)
        url = reverse('user-token-refresh')
        data = {'refresh': str(refresh)}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('access', response.data)

    def test_verify_token(self):
        access = RefreshToken.for_user(self.admin).access_token
        url = reverse('user-token-verify')
        data = {'token': str(access)}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_profile(self):
        self.client.force_authenticate(user=self.admin)
        url = reverse('user-profile')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['username'], 'admin')

    def test_change_password(self):
        self.client.force_authenticate(user=self.admin)
        url = reverse('user-change-password')
        data = {'old_password': 'admin123', 'new_password': 'newpass123'}
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['message'], 'Password changed successfully')

    def test_logout(self):
        self.client.force_authenticate(user=self.admin)
        url = reverse('user-logout')
        response = self.client.post(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['message'], 'Successfully logged out')

    def test_register(self):
        url = reverse('user-register')
        data = {
            'username': 'newuser',
            'password': 'newpass123',
            'email': 'newuser@test.com',
            'role': 'AGENT',
            'phone_number': '5566778899'
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['username'], 'newuser')


class UserManagementAPITest(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='admin',
            email='admin@test.com',
            password='admin123',
            role='ADMIN',
            phone_number='1234567890'
        )
        self.supervisor = User.objects.create_user(
            username='supervisor',
            email='supervisor@test.com',
            password='sup123',
            role='SUPERVISOR',
            phone_number='0987654321'
        )
        self.agent = User.objects.create_user(
            username='agent',
            email='agent@test.com',
            password='agent123',
            role='AGENT',
            phone_number='1122334455',
            supervisor=self.supervisor
        )

    def test_admin_list_users(self):
        self.client.force_authenticate(user=self.admin)
        url = reverse('user-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 3)

    def test_supervisor_list_users(self):
        self.client.force_authenticate(user=self.supervisor)
        url = reverse('user-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        # Supervisor should see themselves and their agents
        self.assertEqual(len(response.data), 2)

    def test_agent_list_users(self):
        self.client.force_authenticate(user=self.agent)
        url = reverse('user-list')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 0)

    def test_admin_create_supervisor(self):
        self.client.force_authenticate(user=self.admin)
        url = reverse('user-list')
        data = {
            'username': 'newsupervisor',
            'password': 'sup123',
            'email': 'newsup@test.com',
            'role': 'SUPERVISOR',
            'phone_number': '3344556677'
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['role'], 'SUPERVISOR')

    def test_supervisor_create_agent(self):
        self.client.force_authenticate(user=self.supervisor)
        url = reverse('user-list')
        data = {
            'username': 'newagent',
            'password': 'agent123',
            'email': 'newagent@test.com',
            'role': 'AGENT',
            'phone_number': '7788990011',
            'supervisor': self.supervisor.id
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['role'], 'AGENT')
        self.assertEqual(response.data['supervisor'], self.supervisor.id)

    def test_supervisor_cannot_create_supervisor(self):
        self.client.force_authenticate(user=self.supervisor)
        url = reverse('user-list')
        data = {
            'username': 'badsupervisor',
            'password': 'sup123',
            'email': 'badsup@test.com',
            'role': 'SUPERVISOR',
            'phone_number': '2233445566'
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_agent_cannot_create_user(self):
        self.client.force_authenticate(user=self.agent)
        url = reverse('user-list')
        data = {
            'username': 'badagent',
            'password': 'agent123',
            'email': 'badagent@test.com',
            'role': 'AGENT',
            'phone_number': '4455667788'
        }
        response = self.client.post(url, data, format='json')
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_supervisors_list(self):
        self.client.force_authenticate(user=self.admin)
        url = reverse('user-supervisors')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['role'], 'SUPERVISOR')

    def test_supervisor_cannot_access_supervisors_list(self):
        self.client.force_authenticate(user=self.supervisor)
        url = reverse('user-supervisors')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_agents_list(self):
        self.client.force_authenticate(user=self.supervisor)
        url = reverse('user-agents')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]['role'], 'AGENT')

    def test_admin_can_access_agents_list(self):
        self.client.force_authenticate(user=self.admin)
        url = reverse('user-agents')
        response = self.client.get(url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)


class PermissionTest(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='admin',
            email='admin@test.com',
            password='admin123',
            role='ADMIN',
            phone_number='1234567890'
        )
        self.supervisor = User.objects.create_user(
            username='supervisor',
            email='supervisor@test.com',
            password='sup123',
            role='SUPERVISOR',
            phone_number='0987654321'
        )
        self.agent = User.objects.create_user(
            username='agent',
            email='agent@test.com',
            password='agent123',
            role='AGENT',
            phone_number='1122334455',
            supervisor=self.supervisor
        )

    def test_is_admin_permission(self):
        from users.permessions import IsAdmin
        permission = IsAdmin()
        request = self.client.get('/').wsgi_request
        request.user = self.admin
        self.assertTrue(permission.has_permission(request, None))
        request.user = self.supervisor
        self.assertFalse(permission.has_permission(request, None))

    def test_is_supervisor_permission(self):
        from users.permessions import IsSupervisor
        permission = IsSupervisor()
        request = self.client.get('/').wsgi_request
        request.user = self.supervisor
        self.assertTrue(permission.has_permission(request, None))
        request.user = self.agent
        self.assertFalse(permission.has_permission(request, None))

    def test_is_agent_permission(self):
        from users.permessions import IsAgent
        permission = IsAgent()
        request = self.client.get('/').wsgi_request
        request.user = self.agent
        self.assertTrue(permission.has_permission(request, None))
        request.user = self.admin
        self.assertFalse(permission.has_permission(request, None))
