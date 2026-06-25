"""Authentication API Tests — run with: python manage.py test tests.test_auth"""
from rest_framework.test import APITestCase
from rest_framework import status
from django.urls import reverse
from authentication.models import User


class RegistrationTests(APITestCase):
    def test_customer_registration_success(self):
        data = {'email': 'customer@test.com', 'first_name': 'John', 'last_name': 'Doe',
                'phone_number': '08012345678', 'role': 'customer',
                'password': 'securepass123', 'password_confirm': 'securepass123'}
        response = self.client.post(reverse('register'), data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('tokens', response.data)

    def test_password_mismatch_rejected(self):
        data = {'email': 't@t.com', 'first_name': 'A', 'last_name': 'B', 'role': 'customer',
                'password': 'aaa12345', 'password_confirm': 'bbb12345'}
        self.assertEqual(self.client.post(reverse('register'), data).status_code, 400)

    def test_admin_self_register_blocked(self):
        data = {'email': 'a@a.com', 'first_name': 'A', 'last_name': 'B', 'role': 'admin',
                'password': 'aaa12345', 'password_confirm': 'aaa12345'}
        self.assertEqual(self.client.post(reverse('register'), data).status_code, 400)

    def test_duplicate_email_rejected(self):
        User.objects.create_user(email='dup@test.com', password='p', first_name='A', last_name='B')
        data = {'email': 'dup@test.com', 'first_name': 'C', 'last_name': 'D', 'role': 'customer',
                'password': 'securepass123', 'password_confirm': 'securepass123'}
        self.assertEqual(self.client.post(reverse('register'), data).status_code, 400)


class LoginTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(email='u@t.com', password='pass123', first_name='A', last_name='B')

    def test_login_success(self):
        r = self.client.post(reverse('login'), {'email': 'u@t.com', 'password': 'pass123'})
        self.assertEqual(r.status_code, 200)
        self.assertIn('access', r.data['tokens'])

    def test_wrong_password(self):
        self.assertEqual(self.client.post(reverse('login'), {'email': 'u@t.com', 'password': 'wrong'}).status_code, 400)

    def test_suspended_user(self):
        self.user.is_suspended = True; self.user.save()
        self.assertEqual(self.client.post(reverse('login'), {'email': 'u@t.com', 'password': 'pass123'}).status_code, 400)
