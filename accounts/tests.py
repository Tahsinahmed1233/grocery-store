from django.test import TestCase

from .models import User


class UserModelTests(TestCase):
    def test_default_role_is_customer(self):
        user = User.objects.create_user(username='alice', password='test-password-123')
        self.assertEqual(user.role, User.Role.CUSTOMER)
        self.assertFalse(user.is_staff)

    def test_admin_role_sets_is_staff(self):
        user = User.objects.create_user(
            username='manager',
            password='test-password-123',
            role=User.Role.ADMIN,
        )
        self.assertEqual(user.role, User.Role.ADMIN)
        self.assertTrue(user.is_staff)

    def test_superuser_gets_admin_role_and_is_staff(self):
        user = User.objects.create_superuser(
            username='root',
            email='root@example.com',
            password='test-password-123',
            role=User.Role.CUSTOMER,
        )
        self.assertEqual(user.role, User.Role.ADMIN)
        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_superuser)
