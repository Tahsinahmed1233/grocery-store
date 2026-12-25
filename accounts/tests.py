from django.test import Client, TestCase
from django.urls import reverse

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


class AccountsAuthViewTests(TestCase):
    def test_home_page_anonymous_shows_auth_links_and_hides_manage_store(self):
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Sign up')
        self.assertContains(response, 'Log in')
        self.assertNotContains(response, 'Manage store')

    def test_signup_creates_customer_and_ignores_tampered_admin_fields(self):
        response = self.client.post(
            reverse('accounts:signup'),
            {
                'username': 'newcustomer',
                'email': 'customer@example.com',
                'password1': 'StrongPass!987',
                'password2': 'StrongPass!987',
                'role': User.Role.ADMIN,
                'is_staff': 'true',
                'is_superuser': 'true',
            },
            follow=True,
        )
        self.assertRedirects(response, reverse('home'))
        user = User.objects.get(username='newcustomer')
        self.assertEqual(user.role, User.Role.CUSTOMER)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertContains(response, 'newcustomer')
        self.assertContains(response, 'Log out')
        self.assertContains(response, 'csrfmiddlewaretoken')
        self.assertNotContains(response, 'Manage store')

    def test_login_and_logout_post_only_with_csrf(self):
        User.objects.create_user(username='bob', password='StrongPass!987')

        login_response = self.client.post(
            reverse('accounts:login'),
            {'username': 'bob', 'password': 'StrongPass!987'},
            follow=True,
        )
        self.assertRedirects(login_response, reverse('home'))
        self.assertContains(login_response, 'bob')
        self.assertContains(login_response, 'Welcome back, bob!')
        self.assertNotContains(login_response, 'Manage store')

        # GET logout must not be allowed
        get_logout = self.client.get(reverse('accounts:logout'))
        self.assertEqual(get_logout.status_code, 405)
        self.assertTrue(get_logout.wsgi_request.user.is_authenticated)

        # POST logout logs out the user
        post_logout = self.client.post(reverse('accounts:logout'), follow=True)
        self.assertRedirects(post_logout, reverse('home'))
        self.assertFalse(post_logout.wsgi_request.user.is_authenticated)
        self.assertContains(post_logout, 'You have been logged out.')
        self.assertContains(post_logout, 'Log in')

    def test_logout_enforces_csrf(self):
        User.objects.create_user(username='csrfuser', password='StrongPass!987')
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(User.objects.get(username='csrfuser'))
        response = csrf_client.post(reverse('accounts:logout'))
        self.assertEqual(response.status_code, 403)

    def test_manage_store_link_visible_only_to_admin_role(self):
        customer = User.objects.create_user(
            username='regular',
            password='StrongPass!987',
            role=User.Role.CUSTOMER,
            is_staff=True,
        )
        self.client.force_login(customer)
        customer_home = self.client.get(reverse('home'))
        self.assertNotContains(customer_home, 'Manage store')
        self.assertNotContains(customer_home, reverse('admin:index'))

        admin_user = User.objects.create_user(
            username='storeadmin',
            password='StrongPass!987',
            role=User.Role.ADMIN,
        )
        self.client.force_login(admin_user)
        admin_home = self.client.get(reverse('home'))
        self.assertContains(admin_home, 'Manage store')
        self.assertContains(admin_home, reverse('admin:index'))
