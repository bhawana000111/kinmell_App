from django.core.management.base import BaseCommand
from violations.models import ViolationType


class Command(BaseCommand):
    help = 'Create default violation types for trader enforcement'

    def handle(self, *args, **options):
        violation_types = [
            {
                'name': 'Fake Product Listing',
                'description': 'Listing counterfeit, fake, or misrepresented products',
                'severity': 'critical',
                'warning_threshold': 1,
                'suspension_threshold': 2,
                'suspension_days': 30,
                'is_auto_detectable': False
            },
            {
                'name': 'Poor Product Quality',
                'description': 'Consistently selling products that do not meet quality standards',
                'severity': 'high',
                'warning_threshold': 2,
                'suspension_threshold': 4,
                'suspension_days': 14,
                'is_auto_detectable': True,
                'detection_criteria': {'min_rating': 2.0, 'min_reviews': 5}
            },
            {
                'name': 'Late Shipping',
                'description': 'Consistently shipping orders later than promised delivery dates',
                'severity': 'medium',
                'warning_threshold': 3,
                'suspension_threshold': 6,
                'suspension_days': 7,
                'is_auto_detectable': True,
                'detection_criteria': {'late_shipment_rate': 0.3}
            },
            {
                'name': 'Inappropriate Product Images',
                'description': 'Using inappropriate, misleading, or copyrighted images',
                'severity': 'medium',
                'warning_threshold': 2,
                'suspension_threshold': 4,
                'suspension_days': 10,
                'is_auto_detectable': False
            },
            {
                'name': 'Price Manipulation',
                'description': 'Artificially inflating prices or engaging in price fixing',
                'severity': 'high',
                'warning_threshold': 1,
                'suspension_threshold': 3,
                'suspension_days': 21,
                'is_auto_detectable': True,
                'detection_criteria': {'price_increase_threshold': 2.0}
            },
            {
                'name': 'Customer Service Issues',
                'description': 'Poor customer service, unresponsive to customer inquiries',
                'severity': 'medium',
                'warning_threshold': 3,
                'suspension_threshold': 5,
                'suspension_days': 7,
                'is_auto_detectable': True,
                'detection_criteria': {'response_time_hours': 48, 'complaint_rate': 0.2}
            },
            {
                'name': 'Prohibited Items',
                'description': 'Selling items that are prohibited on the platform',
                'severity': 'critical',
                'warning_threshold': 1,
                'suspension_threshold': 1,
                'suspension_days': 60,
                'is_auto_detectable': False
            },
            {
                'name': 'Spam or Duplicate Listings',
                'description': 'Creating multiple listings for the same product or spamming',
                'severity': 'low',
                'warning_threshold': 2,
                'suspension_threshold': 5,
                'suspension_days': 3,
                'is_auto_detectable': True,
                'detection_criteria': {'duplicate_threshold': 3}
            },
            {
                'name': 'Fraudulent Activity',
                'description': 'Engaging in fraudulent transactions or identity theft',
                'severity': 'critical',
                'warning_threshold': 1,
                'suspension_threshold': 1,
                'suspension_days': 365,  # 1 year suspension
                'is_auto_detectable': False
            },
            {
                'name': 'Policy Violations',
                'description': 'General violations of platform terms and conditions',
                'severity': 'medium',
                'warning_threshold': 2,
                'suspension_threshold': 4,
                'suspension_days': 7,
                'is_auto_detectable': False
            }
        ]

        created_count = 0
        for violation_data in violation_types:
            violation_type, created = ViolationType.objects.get_or_create(
                name=violation_data['name'],
                defaults=violation_data
            )
            
            if created:
                self.stdout.write(
                    self.style.SUCCESS(f'Created violation type: {violation_type.name}')
                )
                created_count += 1
            else:
                self.stdout.write(f'Violation type already exists: {violation_type.name}')

        self.stdout.write(
            self.style.SUCCESS(f'Violation types setup completed! Created {created_count} new types.')
        )
