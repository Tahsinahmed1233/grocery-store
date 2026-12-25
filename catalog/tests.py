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


class CatalogViewTests(TestCase):
    def setUp(self):
        self.fruits = Category.objects.create(name='Fruits', slug='fruits')
        self.dairy = Category.objects.create(name='Dairy', slug='dairy')

        self.apple = Product.objects.create(
            category=self.fruits,
            name='Red Apple',
            description='Crisp Himalayan orchard fruit',
            unit='1 kg',
            price=Decimal('220.00'),
            stock=15,
            rating=Decimal('4.70'),
            image_url='',
            is_active=True,
        )
        self.mango = Product.objects.create(
            category=self.fruits,
            name='Sweet Mango',
            description='Juicy Rajshahi summer treat',
            unit='1 kg',
            price=Decimal('160.00'),
            stock=0,
            rating=Decimal('4.20'),
            image_url='',
            is_active=True,
        )
        self.milk = Product.objects.create(
            category=self.dairy,
            name='Fresh Milk',
            description='Organic full cream bottle',
            unit='1 liter',
            price=Decimal('110.00'),
            stock=25,
            rating=Decimal('3.80'),
            image_url='',
            is_active=True,
        )
        self.hidden = Product.objects.create(
            category=self.dairy,
            name='Inactive Cheese',
            description='Should never be shown',
            unit='200 g',
            price=Decimal('300.00'),
            stock=10,
            rating=Decimal('4.90'),
            is_active=False,
        )

    def test_catalog_open_to_everyone_and_links_present(self):
        home_resp = self.client.get(reverse('home'))
        self.assertContains(home_resp, reverse('catalog:product_list'))

        resp = self.client.get(reverse('catalog:product_list'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Red Apple')
        self.assertContains(resp, 'Sweet Mango')
        self.assertContains(resp, 'Fresh Milk')
        self.assertNotContains(resp, 'Inactive Cheese')
        self.assertContains(resp, '৳220.00')
        self.assertContains(resp, 'In stock')
        self.assertContains(resp, 'Out of stock')
        self.assertContains(resp, 'No image')
        self.assertContains(resp, '3 products found')

    def test_search_by_name_and_description(self):
        by_name = self.client.get(reverse('catalog:product_list'), {'q': 'Mango'})
        self.assertContains(by_name, 'Sweet Mango')
        self.assertNotContains(by_name, 'Red Apple')
        self.assertContains(by_name, 'value="Mango"')

        by_desc = self.client.get(reverse('catalog:product_list'), {'q': 'orchard'})
        self.assertContains(by_desc, 'Red Apple')
        self.assertNotContains(by_desc, 'Fresh Milk')

    def test_individual_filters(self):
        by_cat = self.client.get(reverse('catalog:product_list'), {'category': 'dairy'})
        self.assertContains(by_cat, 'Fresh Milk')
        self.assertNotContains(by_cat, 'Red Apple')

        by_min_price = self.client.get(reverse('catalog:product_list'), {'min_price': '150'})
        self.assertContains(by_min_price, 'Red Apple')
        self.assertContains(by_min_price, 'Sweet Mango')
        self.assertNotContains(by_min_price, 'Fresh Milk')

        by_max_price = self.client.get(reverse('catalog:product_list'), {'max_price': '160'})
        self.assertContains(by_max_price, 'Sweet Mango')
        self.assertContains(by_max_price, 'Fresh Milk')
        self.assertNotContains(by_max_price, 'Red Apple')

        by_rating = self.client.get(reverse('catalog:product_list'), {'min_rating': '4.5'})
        self.assertContains(by_rating, 'Red Apple')
        self.assertNotContains(by_rating, 'Sweet Mango')
        self.assertNotContains(by_rating, 'Fresh Milk')

    def test_combined_filters_and_empty_state(self):
        resp = self.client.get(
            reverse('catalog:product_list'),
            {
                'q': 'Rajshahi',
                'category': 'fruits',
                'min_price': '150',
                'max_price': '200',
                'min_rating': '4.0',
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, '1 product found')
        self.assertContains(resp, 'Sweet Mango')
        self.assertNotContains(resp, 'Red Apple')
        self.assertContains(resp, 'Clear filters')
        self.assertContains(resp, 'value="Rajshahi"')
        self.assertContains(resp, 'value="150"')
        self.assertContains(resp, 'value="200"')
        self.assertContains(resp, 'value="4.0"')

        empty_resp = self.client.get(reverse('catalog:product_list'), {'q': 'zzz-not-here'})
        self.assertEqual(empty_resp.status_code, 200)
        self.assertContains(empty_resp, 'No products found')
        self.assertContains(empty_resp, '0 products found')

    def test_invalid_filter_values_are_ignored(self):
        resp = self.client.get(
            reverse('catalog:product_list'),
            {
                'category': 'unknown-cat',
                'min_price': 'abc',
                'max_price': 'NaN',
                'min_rating': 'Infinity',
                'page': 'bad',
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, '3 products found')

        resp_neg = self.client.get(
            reverse('catalog:product_list'),
            {'min_price': '-10', 'max_price': '-1', 'min_rating': '6'},
        )
        self.assertEqual(resp_neg.status_code, 200)
        self.assertContains(resp_neg, '3 products found')

    def test_pagination_twelve_per_page_and_preserves_filters(self):
        for i in range(15):
            Product.objects.create(
                category=self.fruits,
                name=f'Extra Fruit {i:02d}',
                description='Bulk seasonal item',
                unit='1 kg',
                price=Decimal('100.00'),
                stock=10,
                rating=Decimal('4.00'),
                is_active=True,
            )

        page1 = self.client.get(
            reverse('catalog:product_list'),
            {'category': 'fruits', 'min_price': '50'},
        )
        self.assertEqual(page1.status_code, 200)
        self.assertEqual(len(page1.context['page_obj'].object_list), 12)
        self.assertEqual(page1.context['total_results'], 17)
        self.assertContains(page1, 'category=fruits&amp;min_price=50&amp;page=2')

        page2 = self.client.get(
            reverse('catalog:product_list'),
            {'category': 'fruits', 'min_price': '50', 'page': '2'},
        )
        self.assertEqual(page2.status_code, 200)
        self.assertEqual(len(page2.context['page_obj'].object_list), 5)
        self.assertContains(page2, 'category=fruits&amp;min_price=50&amp;page=1')

    def test_product_detail_active_and_inactive_404(self):
        ok_resp = self.client.get(reverse('catalog:product_detail', args=[self.apple.pk]))
        self.assertEqual(ok_resp.status_code, 200)
        self.assertContains(ok_resp, 'Red Apple')
        self.assertContains(ok_resp, 'Crisp Himalayan orchard fruit')
        self.assertContains(ok_resp, '৳220.00')

        not_found = self.client.get(reverse('catalog:product_detail', args=[self.hidden.pk]))
        self.assertEqual(not_found.status_code, 404)
