from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from products.models import Category, Brand, Product, ProductImage, ProductAttribute, ProductAttributeValue
from decimal import Decimal
import uuid

User = get_user_model()


class Command(BaseCommand):
    help = 'Populate database with sample data for testing'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Starting to populate sample data...'))
        
        # Create sample categories
        self.create_categories()
        
        # Create sample brands
        self.create_brands()
        
        # Create sample products
        self.create_products()
        
        self.stdout.write(self.style.SUCCESS('Sample data populated successfully!'))

    def create_categories(self):
        """Create sample categories"""
        categories_data = [
            {'name': 'Electronics', 'description': 'Electronic devices and gadgets', 'sort_order': 1},
            {'name': 'Fashion', 'description': 'Clothing, shoes, and accessories', 'sort_order': 2},
            {'name': 'Home & Garden', 'description': 'Home improvement and garden supplies', 'sort_order': 3},
            {'name': 'Sports & Fitness', 'description': 'Sports equipment and fitness gear', 'sort_order': 4},
            {'name': 'Books', 'description': 'Books and educational materials', 'sort_order': 5},
            {'name': 'Health & Beauty', 'description': 'Health and beauty products', 'sort_order': 6},
        ]
        
        for cat_data in categories_data:
            category, created = Category.objects.get_or_create(
                name=cat_data['name'],
                defaults={
                    'description': cat_data['description'],
                    'sort_order': cat_data['sort_order'],
                    'is_active': True
                }
            )
            if created:
                self.stdout.write(f'Created category: {category.name}')

    def create_brands(self):
        """Create sample brands"""
        brands_data = [
            {'name': 'TechPro', 'description': 'Premium technology brand'},
            {'name': 'StyleMax', 'description': 'Fashion and lifestyle brand'},
            {'name': 'HomeComfort', 'description': 'Home and living essentials'},
            {'name': 'FitLife', 'description': 'Sports and fitness equipment'},
            {'name': 'BookWorld', 'description': 'Educational and entertainment books'},
            {'name': 'BeautyPlus', 'description': 'Health and beauty products'},
        ]
        
        for brand_data in brands_data:
            brand, created = Brand.objects.get_or_create(
                name=brand_data['name'],
                defaults={
                    'description': brand_data['description'],
                    'is_active': True
                }
            )
            if created:
                self.stdout.write(f'Created brand: {brand.name}')

    def create_products(self):
        """Create sample products"""
        # Create or get a sample seller
        seller, created = User.objects.get_or_create(
            email='seller@kinmel.com',
            defaults={
                'first_name': 'Sample',
                'last_name': 'Seller',
                'role': 'trader',
                'is_active': True
            }
        )
        if created:
            seller.set_password('samplepassword123')
            seller.save()
            self.stdout.write(f'Created sample seller: {seller.email}')

        # Get categories and brands
        electronics = Category.objects.get(name='Electronics')
        fashion = Category.objects.get(name='Fashion')
        home = Category.objects.get(name='Home & Garden')
        sports = Category.objects.get(name='Sports & Fitness')

        techpro = Brand.objects.get(name='TechPro')
        stylemax = Brand.objects.get(name='StyleMax')
        homecomfort = Brand.objects.get(name='HomeComfort')
        fitlife = Brand.objects.get(name='FitLife')
        
        products_data = [
            {
                'title': 'Wireless Bluetooth Headphones',
                'description': 'High-quality wireless headphones with noise cancellation and 30-hour battery life.',
                'category': electronics,
                'brand': techpro,
                'seller': seller,
                'price': Decimal('199.99'),
                'compare_price': Decimal('249.99'),
                'cost_price': Decimal('120.00'),
                'sku': 'WBH-001',
                'stock_quantity': 50,
                'weight': Decimal('0.3'),
                'is_active': True,
                'is_featured': True,
            },
            {
                'title': 'Smart Fitness Watch',
                'description': 'Advanced fitness tracker with heart rate monitoring, GPS, and smartphone integration.',
                'category': electronics,
                'brand': techpro,
                'seller': seller,
                'price': Decimal('299.99'),
                'compare_price': Decimal('399.99'),
                'cost_price': Decimal('180.00'),
                'sku': 'SFW-002',
                'stock_quantity': 30,
                'weight': Decimal('0.1'),
                'is_active': True,
                'is_featured': True,
            },
            {
                'title': 'Premium Cotton T-Shirt',
                'description': 'Comfortable 100% organic cotton t-shirt available in multiple colors and sizes.',
                'category': fashion,
                'brand': stylemax,
                'seller': seller,
                'price': Decimal('29.99'),
                'compare_price': Decimal('39.99'),
                'cost_price': Decimal('15.00'),
                'sku': 'PCT-003',
                'stock_quantity': 100,
                'weight': Decimal('0.2'),
                'is_active': True,
                'is_featured': False,
            },
            {
                'title': 'Ergonomic Office Chair',
                'description': 'Comfortable ergonomic office chair with lumbar support and adjustable height.',
                'category': home,
                'brand': homecomfort,
                'seller': seller,
                'price': Decimal('249.99'),
                'compare_price': Decimal('349.99'),
                'cost_price': Decimal('150.00'),
                'sku': 'EOC-004',
                'stock_quantity': 20,
                'weight': Decimal('15.0'),
                'is_active': True,
                'is_featured': True,
            },
            {
                'title': 'Yoga Mat Premium',
                'description': 'Non-slip premium yoga mat made from eco-friendly materials.',
                'category': sports,
                'brand': fitlife,
                'seller': seller,
                'price': Decimal('49.99'),
                'compare_price': Decimal('69.99'),
                'cost_price': Decimal('25.00'),
                'sku': 'YMP-005',
                'stock_quantity': 75,
                'weight': Decimal('1.5'),
                'is_active': True,
                'is_featured': False,
            },
            {
                'title': 'Wireless Charging Pad',
                'description': 'Fast wireless charging pad compatible with all Qi-enabled devices.',
                'category': electronics,
                'brand': techpro,
                'seller': seller,
                'price': Decimal('39.99'),
                'compare_price': Decimal('59.99'),
                'cost_price': Decimal('20.00'),
                'sku': 'WCP-006',
                'stock_quantity': 60,
                'weight': Decimal('0.4'),
                'is_active': True,
                'is_featured': False,
            },
        ]
        
        for product_data in products_data:
            product, created = Product.objects.get_or_create(
                sku=product_data['sku'],
                defaults=product_data
            )
            if created:
                self.stdout.write(f'Created product: {product.title}')

    def create_product_attributes(self, product):
        """Create sample attributes for products"""
        if 'Headphones' in product.title:
            # Color attribute
            color_attr, _ = ProductAttribute.objects.get_or_create(
                name='Color',
                defaults={'is_required': True}
            )
            ProductAttributeValue.objects.get_or_create(
                attribute=color_attr,
                value='Black',
                defaults={'sort_order': 1}
            )

            # Connectivity attribute
            conn_attr, _ = ProductAttribute.objects.get_or_create(
                name='Connectivity',
                defaults={'is_required': False}
            )
            ProductAttributeValue.objects.get_or_create(
                attribute=conn_attr,
                value='Bluetooth 5.0',
                defaults={'sort_order': 1}
            )
            
        elif 'T-Shirt' in product.title:
            # Size attribute
            size_attr, _ = ProductAttribute.objects.get_or_create(
                name='Size',
                defaults={'is_required': True}
            )
            ProductAttributeValue.objects.get_or_create(
                attribute=size_attr,
                value='Medium',
                defaults={'sort_order': 1}
            )

            # Color attribute
            color_attr, _ = ProductAttribute.objects.get_or_create(
                name='Color',
                defaults={'is_required': True}
            )
            ProductAttributeValue.objects.get_or_create(
                attribute=color_attr,
                value='Blue',
                defaults={'sort_order': 1}
            )
            
        elif 'Chair' in product.title:
            # Material attribute
            material_attr, _ = ProductAttribute.objects.get_or_create(
                name='Material',
                defaults={'is_required': False}
            )
            ProductAttributeValue.objects.get_or_create(
                attribute=material_attr,
                value='Mesh and Fabric',
                defaults={'sort_order': 1}
            )
