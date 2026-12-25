from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import IntegrityError
from django.test import TestCase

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
