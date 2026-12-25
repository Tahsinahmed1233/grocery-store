from decimal import Decimal

from django.core.management.base import BaseCommand

from catalog.models import Category, Product

SEED_DATA = [
    {
        'name': 'Fresh Produce',
        'slug': 'fresh-produce',
        'products': [
            ('Potato (Aloo)', 'Fresh local potatoes suitable for everyday cooking.', '1 kg', '55.00', 120, '4.60'),
            ('Red Onion (Deshi)', 'Aromatic local red onions.', '1 kg', '95.00', 80, '4.40'),
            ('Fresh Tomato', 'Ripe red tomatoes packed daily.', '1 kg', '80.00', 60, '4.20'),
            ('Green Banana (Kacha Kola)', 'Nutritious raw bananas for curries.', '4 pcs', '40.00', 45, '4.00'),
            ('Fresh Coriander Leaves', 'Crisp fragrant coriander bunch.', '100 g', '20.00', 50, '4.50'),
        ],
    },
    {
        'name': 'Dairy & Eggs',
        'slug': 'dairy-eggs',
        'products': [
            ('Pasteurized Liquid Milk', 'Full cream fresh pasteurized milk.', '1 liter', '105.00', 70, '4.70'),
            ('Farm Fresh Brown Eggs', 'Clean farm-sourced brown shell eggs.', '12 pcs', '160.00', 90, '4.80'),
            ('Plain Yogurt (Tok Doi)', 'Thick unsweetened traditional curd.', '500 g', '90.00', 35, '4.30'),
            ('Salted Butter', 'Creamy salted table butter.', '200 g', '260.00', 25, '4.50'),
            ('Mozzarella Cheese Block', 'Soft melting mozzarella block.', '250 g', '320.00', 20, '4.10'),
        ],
    },
    {
        'name': 'Rice, Pulses & Oils',
        'slug': 'rice-pulses-oils',
        'products': [
            ('Miniket Rice', 'Polished fine grain daily rice.', '5 kg', '375.00', 50, '4.60'),
            ('Chinigura Aromatic Rice', 'Fragrant Bangladeshi short-grain rice.', '1 kg', '155.00', 40, '4.90'),
            ('Red Lentils (Mosur Dal)', 'Clean split red lentils.', '1 kg', '140.00', 65, '4.40'),
            ('Soybean Cooking Oil', 'Fortified refined soybean oil.', '2 liter', '345.00', 55, '4.20'),
            ('Pure Mustard Oil', 'Cold-pressed pungent mustard oil.', '500 ml', '190.00', 30, '4.70'),
        ],
    },
    {
        'name': 'Bakery & Breakfast',
        'slug': 'bakery-breakfast',
        'products': [
            ('Whole Wheat Bread', 'Soft sliced brown bread.', '400 g', '75.00', 40, '4.10'),
            ('Classic White Bread', 'Freshly baked sandwich loaf.', '400 g', '65.00', 45, '3.90'),
            ('Rolled Oats', 'High-fiber breakfast rolled oats.', '500 g', '240.00', 30, '4.50'),
            ('Natural Honey', 'Pure golden floral honey.', '250 g', '290.00', 25, '4.80'),
            ('Crunchy Peanut Butter', 'Roasted peanut spread with crunch.', '340 g', '310.00', 18, '4.30'),
        ],
    },
    {
        'name': 'Beverages & Snacks',
        'slug': 'beverages-snacks',
        'products': [
            ('Black Tea (Leaf)', 'Strong Sylhet leaf tea blend.', '400 g', '220.00', 60, '4.60'),
            ('Instant Coffee Jar', 'Smooth rich instant coffee.', '100 g', '420.00', 25, '4.40'),
            ('Mango Fruit Juice', 'Chilled ripe mango beverage.', '1 liter', '150.00', 50, '4.00'),
            ('Roasted Salted Almonds', 'Crunchy lightly salted almonds.', '200 g', '380.00', 22, '4.70'),
            ('Cream Cracker Biscuits', 'Light crispy tea-time crackers.', '200 g', '55.00', 75, '3.80'),
        ],
    },
]


class Command(BaseCommand):
    help = 'Seed 5 grocery categories and 25 products without duplicating or overwriting edits.'

    def handle(self, *args, **options):
        created_categories = 0
        created_products = 0

        for cat_data in SEED_DATA:
            category, cat_created = Category.objects.get_or_create(
                slug=cat_data['slug'],
                defaults={'name': cat_data['name']},
            )
            if cat_created:
                created_categories += 1

            for name, description, unit, price, stock, rating in cat_data['products']:
                _, prod_created = Product.objects.get_or_create(
                    category=category,
                    name=name,
                    defaults={
                        'description': description,
                        'unit': unit,
                        'price': Decimal(price),
                        'stock': stock,
                        'rating': Decimal(rating),
                        'image_url': '',
                        'is_active': True,
                    },
                )
                if prod_created:
                    created_products += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'Seed complete: {created_categories} new category(ies), '
                f'{created_products} new product(s) created. '
                f'Totals: {Category.objects.count()} categories, {Product.objects.count()} products.'
            )
        )
