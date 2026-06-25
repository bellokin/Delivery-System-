"""Role-based permission tests."""
from rest_framework.test import APITestCase
from authentication.models import User
from riders.models import RiderProfile


class PermissionTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            email='admin@t.com', password='pass', first_name='A', last_name='D', role='admin', is_staff=True)
        self.customer = User.objects.create_user(
            email='cust@t.com', password='pass', first_name='C', last_name='U', role='customer')
        self.rider_user = User.objects.create_user(
            email='rider@t.com', password='pass', first_name='R', last_name='U', role='rider')

    def test_only_admin_sees_pending_riders(self):
        self.client.force_authenticate(user=self.customer)
        r = self.client.get('/api/admin/riders/pending/')
        self.assertEqual(r.status_code, 403)

    def test_admin_can_see_pending_riders(self):
        self.client.force_authenticate(user=self.admin)
        r = self.client.get('/api/admin/riders/pending/')
        self.assertEqual(r.status_code, 200)

    def test_customer_cannot_access_rider_profile(self):
        self.client.force_authenticate(user=self.customer)
        r = self.client.get('/api/riders/profile/')
        self.assertEqual(r.status_code, 403)
