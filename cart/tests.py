from decimal import Decimal
from urllib.parse import urlencode

from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.test import Client, TestCase
from django.urls import reverse

from catalog.models import Category, Product

from .models import Cart, CartItem

User = get_user_model()


class CartModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='bob', password='test-password-123')
        self.category = Category.objects.create(name='Dairy', slug='dairy')
        self.product = Product.objects.create(
            category=self.category,
            name='Milk',
            unit='liter',
            price=Decimal('2.25'),
            stock=20,
        )
        self.cart = Cart.objects.create(user=self.user)

    def test_one_cart_per_user(self):
        with self.assertRaises(IntegrityError):
            Cart.objects.create(user=self.user)

    def test_unique_product_per_cart(self):
        CartItem.objects.create(cart=self.cart, product=self.product, quantity=2)
        with self.assertRaises(IntegrityError):
            CartItem.objects.create(cart=self.cart, product=self.product, quantity=1)

    def test_quantity_must_be_at_least_one(self):
        with self.assertRaises(IntegrityError):
            CartItem.objects.create(cart=self.cart, product=self.product, quantity=0)


class CartViewTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user(username='alice', password='StrongPass!987')
        self.bob = User.objects.create_user(username='bob', password='StrongPass!987')
        self.category = Category.objects.create(name='Produce', slug='produce')

        self.tomato = Product.objects.create(
            category=self.category,
            name='Fresh Tomato',
            unit='1 kg',
            price=Decimal('80.00'),
            stock=5,
            rating=Decimal('4.50'),
            is_active=True,
        )
        self.onion = Product.objects.create(
            category=self.category,
            name='Red Onion',
            unit='1 kg',
            price=Decimal('95.00'),
            stock=10,
            rating=Decimal('4.30'),
            is_active=True,
        )
        self.out_of_stock = Product.objects.create(
            category=self.category,
            name='Sold Out Lime',
            unit='4 pcs',
            price=Decimal('30.00'),
            stock=0,
            rating=Decimal('4.00'),
            is_active=True,
        )
        self.inactive = Product.objects.create(
            category=self.category,
            name='Hidden Garlic',
            unit='500 g',
            price=Decimal('120.00'),
            stock=10,
            rating=Decimal('4.10'),
            is_active=False,
        )

    def test_add_to_cart_controls_visible_on_catalog_and_detail(self):
        list_resp = self.client.get(reverse('catalog:product_list'))
        self.assertContains(list_resp, 'Add to cart')
        self.assertContains(list_resp, reverse('cart:add', args=[self.tomato.pk]))

        detail_resp = self.client.get(reverse('catalog:product_detail', args=[self.tomato.pk]))
        self.assertContains(detail_resp, 'Add to cart')
        self.assertContains(detail_resp, reverse('cart:add', args=[self.tomato.pk]))

    def test_logged_out_add_redirects_to_login_then_back_to_product(self):
        add_url = reverse('cart:add', args=[self.tomato.pk])
        product_url = reverse('catalog:product_detail', args=[self.tomato.pk])
        expected_login = f"{reverse('accounts:login')}?{urlencode({'next': product_url})}"

        resp = self.client.post(add_url, {'quantity': '1'})
        self.assertRedirects(resp, expected_login)
        self.assertEqual(CartItem.objects.count(), 0)

        # Logging in with next sends user right back to the product detail page
        login_resp = self.client.post(
            expected_login,
            {'username': 'alice', 'password': 'StrongPass!987'},
        )
        self.assertRedirects(login_resp, product_url)

    def test_logged_out_cart_page_redirects_to_login(self):
        resp = self.client.get(reverse('cart:detail'))
        expected_login = f"{reverse('accounts:login')}?{urlencode({'next': reverse('cart:detail')})}"
        self.assertRedirects(resp, expected_login)

    def test_empty_cart_message_and_catalog_link(self):
        self.client.force_login(self.alice)
        resp = self.client.get(reverse('cart:detail'))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Your cart is empty')
        self.assertContains(resp, reverse('catalog:product_list'))
        self.assertContains(resp, 'aria-label="Items in cart"')

    def test_add_same_product_increases_quantity_and_updates_navbar_count(self):
        self.client.force_login(self.alice)
        add_url = reverse('cart:add', args=[self.tomato.pk])

        self.client.post(add_url, {'quantity': '2'}, follow=True)
        resp = self.client.post(add_url, {'quantity': '1'}, follow=True)

        self.assertEqual(CartItem.objects.filter(cart__user=self.alice).count(), 1)
        item = CartItem.objects.get(cart__user=self.alice, product=self.tomato)
        self.assertEqual(item.quantity, 3)
        self.assertEqual(resp.context['cart_item_count'], 3)

        cart_resp = self.client.get(reverse('cart:detail'))
        self.assertContains(cart_resp, 'Fresh Tomato')
        self.assertContains(cart_resp, '1 kg')
        self.assertContains(cart_resp, '৳80.00')
        self.assertContains(cart_resp, '৳240.00')

    def test_quantity_validation_and_stock_limits(self):
        self.client.force_login(self.alice)
        add_url = reverse('cart:add', args=[self.tomato.pk])

        for bad_qty in ('0', '-2', '1.5', 'abc', '1_0', '', '6'):
            self.client.post(add_url, {'quantity': bad_qty}, follow=True)
        self.assertEqual(CartItem.objects.count(), 0)

        # Add 3 successfully, then adding 3 more exceeds stock (5)
        self.client.post(add_url, {'quantity': '3'})
        resp = self.client.post(add_url, {'quantity': '3'}, follow=True)
        self.assertContains(resp, 'Cannot add 3 more')
        item = CartItem.objects.get(cart__user=self.alice, product=self.tomato)
        self.assertEqual(item.quantity, 3)

        # Update rejects invalid or over-stock quantities
        update_url = reverse('cart:update', args=[item.pk])
        for bad_qty in ('0', '-1', '2.5', 'text', '99'):
            self.client.post(update_url, {'quantity': bad_qty}, follow=True)
        item.refresh_from_db()
        self.assertEqual(item.quantity, 3)

    def test_out_of_stock_and_inactive_products_cannot_be_added(self):
        self.client.force_login(self.alice)

        resp_oos = self.client.post(
            reverse('cart:add', args=[self.out_of_stock.pk]),
            {'quantity': '1'},
            follow=True,
        )
        self.assertContains(resp_oos, 'out of stock')

        resp_inactive = self.client.post(
            reverse('cart:add', args=[self.inactive.pk]),
            {'quantity': '1'},
            follow=True,
        )
        self.assertContains(resp_inactive, 'no longer available')
        self.assertEqual(CartItem.objects.count(), 0)

    def test_stock_drop_and_deactivation_warn_and_exclude_from_total(self):
        self.client.force_login(self.alice)
        self.client.post(reverse('cart:add', args=[self.tomato.pk]), {'quantity': '4'})
        self.client.post(reverse('cart:add', args=[self.onion.pk]), {'quantity': '2'})

        # Tomato stock drops below cart quantity; check warning and exclusion
        self.tomato.stock = 2
        self.tomato.save()

        cart_resp = self.client.get(reverse('cart:detail'))
        self.assertContains(cart_resp, 'Only 2 left in stock')
        self.assertEqual(cart_resp.context['cart_total'], Decimal('190.00'))
        self.assertEqual(cart_resp.context['excluded_count'], 1)

        # Now onion becomes inactive too; total drops to 0.00
        self.onion.is_active = False
        self.onion.save()

        cart_resp2 = self.client.get(reverse('cart:detail'))
        self.assertContains(cart_resp2, 'no longer available')
        self.assertEqual(cart_resp2.context['cart_total'], Decimal('0.00'))
        self.assertEqual(cart_resp2.context['excluded_count'], 2)

    def test_update_and_remove_cart_item(self):
        self.client.force_login(self.alice)
        self.client.post(reverse('cart:add', args=[self.onion.pk]), {'quantity': '2'})
        item = CartItem.objects.get(cart__user=self.alice, product=self.onion)

        update_resp = self.client.post(
            reverse('cart:update', args=[item.pk]),
            {'quantity': '4'},
            follow=True,
        )
        self.assertRedirects(update_resp, reverse('cart:detail'))
        self.assertEqual(update_resp.context['cart_total'], Decimal('380.00'))
        self.assertEqual(update_resp.context['cart_item_count'], 4)

        remove_resp = self.client.post(reverse('cart:remove', args=[item.pk]), follow=True)
        self.assertRedirects(remove_resp, reverse('cart:detail'))
        self.assertFalse(CartItem.objects.filter(pk=item.pk).exists())
        self.assertContains(remove_resp, 'Your cart is empty')
        self.assertEqual(remove_resp.context['cart_item_count'], 0)

    def test_post_only_and_csrf_enforced(self):
        self.client.force_login(self.alice)
        self.client.post(reverse('cart:add', args=[self.tomato.pk]), {'quantity': '1'})
        item = CartItem.objects.get(cart__user=self.alice, product=self.tomato)

        self.assertEqual(self.client.get(reverse('cart:add', args=[self.tomato.pk])).status_code, 405)
        self.assertEqual(self.client.get(reverse('cart:update', args=[item.pk])).status_code, 405)
        self.assertEqual(self.client.get(reverse('cart:remove', args=[item.pk])).status_code, 405)

        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(self.alice)
        self.assertEqual(
            csrf_client.post(reverse('cart:add', args=[self.onion.pk]), {'quantity': '1'}).status_code,
            403,
        )
        self.assertEqual(
            csrf_client.post(reverse('cart:update', args=[item.pk]), {'quantity': '2'}).status_code,
            403,
        )
        self.assertEqual(
            csrf_client.post(reverse('cart:remove', args=[item.pk])).status_code,
            403,
        )

    def test_users_cannot_access_or_modify_other_users_cart(self):
        self.client.force_login(self.alice)
        self.client.post(reverse('cart:add', args=[self.onion.pk]), {'quantity': '2'})
        alice_item = CartItem.objects.get(cart__user=self.alice, product=self.onion)

        bob_client = Client()
        bob_client.force_login(self.bob)
        bob_cart = bob_client.get(reverse('cart:detail'))
        self.assertContains(bob_cart, 'Your cart is empty')
        self.assertNotContains(bob_cart, 'Red Onion')

        self.assertEqual(
            bob_client.post(reverse('cart:update', args=[alice_item.pk]), {'quantity': '1'}).status_code,
            404,
        )
        self.assertEqual(
            bob_client.post(reverse('cart:remove', args=[alice_item.pk])).status_code,
            404,
        )
        alice_item.refresh_from_db()
        self.assertEqual(alice_item.quantity, 2)
