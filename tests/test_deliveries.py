"""Delivery workflow tests — run with: python manage.py test tests.test_deliveries"""
from rest_framework.test import APITestCase
from rest_framework import status
from django.urls import reverse
from authentication.models import User
from riders.models import RiderProfile


class DeliveryTests(APITestCase):
    def setUp(self):
        self.customer = User.objects.create_user(
            email='c@t.com', password='pass123', first_name='C', last_name='U', role='customer')
        self.rider_user = User.objects.create_user(
            email='r@t.com', password='pass123', first_name='R', last_name='U', role='rider')
        self.rider_profile = RiderProfile.objects.create(
            user=self.rider_user, vehicle_type='motorcycle', vehicle_plate='LAG001',
            license_number='LIC001', status='approved')
        self.payload = {
            'sender_name': 'Alice', 'receiver_name': 'Bob',
            'sender_phone': '08011111111', 'receiver_phone': '08022222222',
            'pickup_address': '1 Lagos Island', 'dropoff_address': '5 Victoria Island',
            'pickup_latitude': 6.4550, 'pickup_longitude': 3.3841,
            'dropoff_latitude': 6.4281, 'dropoff_longitude': 3.4219,
            'package_type': 'small_parcel', 'package_weight': 2.5,
        }

    def test_customer_can_create_delivery(self):
        self.client.force_authenticate(user=self.customer)
        r = self.client.post(reverse('delivery_list_create'), self.payload)
        self.assertEqual(r.status_code, status.HTTP_201_CREATED)
        self.assertEqual(r.data['status'], 'pending')
        self.assertGreater(float(r.data['delivery_fee']), 0)

    def test_negative_weight_rejected(self):
        self.client.force_authenticate(user=self.customer)
        bad = {**self.payload, 'package_weight': -1}
        self.assertEqual(self.client.post(reverse('delivery_list_create'), bad).status_code, 400)

    def test_unauthenticated_cannot_create(self):
        self.assertEqual(self.client.post(reverse('delivery_list_create'), self.payload).status_code, 401)

    def test_rider_can_accept_delivery(self):
        self.client.force_authenticate(user=self.customer)
        r = self.client.post(reverse('delivery_list_create'), self.payload)
        delivery_id = r.data['id']
        self.client.force_authenticate(user=self.rider_user)
        r2 = self.client.patch(f'/api/deliveries/{delivery_id}/status/', {'status': 'accepted'})
        self.assertEqual(r2.status_code, 200)

    def test_unapproved_rider_cannot_accept(self):
        self.rider_profile.status = 'pending'; self.rider_profile.save()
        self.client.force_authenticate(user=self.customer)
        r = self.client.post(reverse('delivery_list_create'), self.payload)
        delivery_id = r.data['id']
        self.client.force_authenticate(user=self.rider_user)
        r2 = self.client.patch(f'/api/deliveries/{delivery_id}/status/', {'status': 'accepted'})
        self.assertEqual(r2.status_code, 403)
