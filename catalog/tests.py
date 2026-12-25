from decimal import Decimal
from io import StringIO

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import IntegrityError
from django.db.models import ProtectedError
from django.test import TestCase
from django.urls import reverse

from .models import Category, Product

User = get_user_model()


class CatalogModelTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name='Fruits', slug='fruits')

    def test_category_name_unique(self):
        with self.assertRaises(IntegrityError):
            Category.objects.create(name='Fruits', slug='fruits-2')

    def test_category_slug_unique(self):
        with self.assertRaises(IntegrityError):
            Category.objects.create(name='Fruits 2', slug='fruits')

    def test_product_defaults_and_constraints(self):
        product = Product.objects.create(
            category=self.category,
            name='Apple',
            unit='kg',
            price=Decimal('3.50'),
            stock=10,
        )
        self.assertEqual(product.rating, Decimal('0.00'))
        self.assertTrue(product.is_active)
        self.assertEqual(product.image_url, '')

    def test_category_protect_on_delete(self):
        Product.objects.create(
            category=self.category,
            name='Banana',
            unit='kg',
            price=Decimal('1.99'),
            stock=5,
        )
        with self.assertRaises(ProtectedError):
            self.category.delete()

    def test_product_validation_rejects_negative_price_and_invalid_rating(self):
        bad_price = Product(
            category=self.category,
            name='Bad Price',
            unit='kg',
            price=Decimal('-1.00'),
            stock=1,
        )
        with self.assertRaises(ValidationError):
            bad_price.full_clean()

        bad_rating = Product(
            category=self.category,
            name='Bad Rating',
            unit='kg',
            price=Decimal('2.00'),
            stock=1,
            rating=Decimal('5.50'),
        )
        with self.assertRaises(ValidationError):
            bad_rating.full_clean()


class CatalogAdminTests(TestCase):
    def setUp(self):
        self.customer = User.objects.create_user(
            username='cust',
            password='StrongPass!987',
            role=User.Role.CUSTOMER,
        )
        self.staff_customer = User.objects.create_user(
            username='staffcust',
            password='StrongPass!987',
            role=User.Role.CUSTOMER,
            is_staff=True,
        )
        self.store_admin = User.objects.create_user(
            username='storeadmin',
            password='StrongPass!987',
            role=User.Role.ADMIN,
        )
        self.superuser = User.objects.create_superuser(
            username='super',
            email='super@example.com',
            password='StrongPass!987',
        )
        self.category = Category.objects.create(name='Vegetables', slug='vegetables')
        self.product = Product.objects.create(
            category=self.category,
            name='Carrot',
            unit='1 kg',
            price=Decimal('60.00'),
            stock=30,
            rating=Decimal('4.30'),
        )

    def test_admin_list_configuration(self):
        product_admin = admin.site._registry[Product]
        category_admin = admin.site._registry[Category]

        self.assertEqual(
            product_admin.list_display,
            ('name', 'category', 'price', 'stock', 'rating', 'is_active'),
        )
        self.assertEqual(product_admin.search_fields, ('name',))
        self.assertEqual(product_admin.list_filter, ('category', 'is_active'))
        self.assertEqual(product_admin.list_editable, ('price', 'stock', 'is_active'))
        self.assertEqual(category_admin.prepopulated_fields, {'slug': ('name',)})

    def test_anonymous_and_customers_cannot_access_catalog_admin(self):
        cat_list = reverse('admin:catalog_category_changelist')
        prod_list = reverse('admin:catalog_product_changelist')

        # Anonymous redirected to login
        self.assertEqual(self.client.get(cat_list).status_code, 302)
        self.assertEqual(self.client.get(prod_list).status_code, 302)

        # Normal customer redirected to login (not staff)
        self.client.force_login(self.customer)
        self.assertEqual(self.client.get(cat_list).status_code, 302)
        self.assertEqual(self.client.get(prod_list).status_code, 302)

        # Customer even with is_staff=True gets 403
        self.client.force_login(self.staff_customer)
        self.assertEqual(self.client.get(cat_list).status_code, 403)
        self.assertEqual(self.client.get(prod_list).status_code, 403)

    def test_role_admin_can_crud_category_and_product_but_not_users(self):
        self.client.force_login(self.store_admin)

        # Can view lists
        self.assertEqual(self.client.get(reverse('admin:catalog_category_changelist')).status_code, 200)
        self.assertEqual(self.client.get(reverse('admin:catalog_product_changelist')).status_code, 200)

        # Can add category
        resp = self.client.post(
            reverse('admin:catalog_category_add'),
            {'name': 'Spices', 'slug': 'spices'},
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        new_cat = Category.objects.get(slug='spices')

        # Can add product
        resp = self.client.post(
            reverse('admin:catalog_product_add'),
            {
                'category': new_cat.pk,
                'name': 'Turmeric Powder',
                'description': 'Pure ground turmeric.',
                'unit': '200 g',
                'price': '110.00',
                'stock': '25',
                'rating': '4.50',
                'image_url': '',
                'is_active': 'on',
            },
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        new_prod = Product.objects.get(name='Turmeric Powder')

        # Can edit product
        resp = self.client.post(
            reverse('admin:catalog_product_change', args=[new_prod.pk]),
            {
                'category': new_cat.pk,
                'name': 'Turmeric Powder',
                'description': 'Updated description.',
                'unit': '200 g',
                'price': '125.00',
                'stock': '20',
                'rating': '4.60',
                'image_url': '',
                'is_active': 'on',
            },
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        new_prod.refresh_from_db()
        self.assertEqual(new_prod.price, Decimal('125.00'))

        # Can delete product and empty category
        resp = self.client.post(
            reverse('admin:catalog_product_delete', args=[new_prod.pk]),
            {'post': 'yes'},
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(Product.objects.filter(pk=new_prod.pk).exists())

        resp = self.client.post(
            reverse('admin:catalog_category_delete', args=[new_cat.pk]),
            {'post': 'yes'},
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(Category.objects.filter(pk=new_cat.pk).exists())

        # Cannot manage users
        self.assertEqual(self.client.get(reverse('admin:accounts_user_changelist')).status_code, 403)
        self.assertEqual(self.client.get(reverse('admin:accounts_user_add')).status_code, 403)

    def test_superuser_can_manage_users(self):
        self.client.force_login(self.superuser)
        self.assertEqual(self.client.get(reverse('admin:accounts_user_changelist')).status_code, 200)

    def test_deleting_category_with_products_shows_clear_message(self):
        self.client.force_login(self.store_admin)
        delete_url = reverse('admin:catalog_category_delete', args=[self.category.pk])

        get_resp = self.client.get(delete_url)
        self.assertEqual(get_resp.status_code, 200)
        self.assertContains(get_resp, 'Cannot delete category')

        post_resp = self.client.post(delete_url, {'post': 'yes'}, follow=True)
        self.assertEqual(post_resp.status_code, 200)
        self.assertContains(post_resp, 'Cannot delete category')
        self.assertTrue(Category.objects.filter(pk=self.category.pk).exists())


class SeedProductsCommandTests(TestCase):
    def test_seed_products_creates_expected_counts_and_is_idempotent(self):
        out = StringIO()
        call_command('seed_products', stdout=out)

        self.assertEqual(Category.objects.count(), 5)
        self.assertEqual(Product.objects.count(), 25)
        for product in Product.objects.all():
            self.assertEqual(product.image_url, '')
            self.assertGreater(product.price, Decimal('0.00'))
            self.assertGreaterEqual(product.rating, Decimal('0.00'))
            self.assertLessEqual(product.rating, Decimal('5.00'))

        # Simulate user edits before running command a second time
        first_category = Category.objects.first()
        first_category.name = 'Custom Edited Category'
        first_category.save()

        first_product = Product.objects.first()
        first_product.price = Decimal('999.00')
        first_product.stock = 7
        first_product.rating = Decimal('3.25')
        first_product.save()

        call_command('seed_products', stdout=StringIO())

        self.assertEqual(Category.objects.count(), 5)
        self.assertEqual(Product.objects.count(), 25)

        first_category.refresh_from_db()
        first_product.refresh_from_db()
        self.assertEqual(first_category.name, 'Custom Edited Category')
        self.assertEqual(first_product.price, Decimal('999.00'))
        self.assertEqual(first_product.stock, 7)
        self.assertEqual(first_product.rating, Decimal('3.25'))
