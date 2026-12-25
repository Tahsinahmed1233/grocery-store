from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.db.models import ProtectedError
from django.test import TestCase

from .models import Category, Product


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
