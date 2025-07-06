from django.core.management.base import BaseCommand
from django.utils import timezone
from django.contrib.auth import get_user_model
from datetime import timedelta
from decimal import Decimal

from rewards.models import RewardPointsRule

User = get_user_model()


class Command(BaseCommand):
    help = 'Create default reward points rules'

    def handle(self, *args, **options):
        # Get or create admin user for rule creation
        admin_user = User.objects.filter(is_superuser=True).first()
        if not admin_user:
            self.stdout.write(self.style.ERROR('No admin user found. Please create a superuser first.'))
            return

        now = timezone.now()
        future = now + timedelta(days=365)  # Valid for 1 year

        # Purchase reward rule
        purchase_rule, created = RewardPointsRule.objects.get_or_create(
            rule_type='purchase',
            name='Standard Purchase Rewards',
            defaults={
                'points_per_dollar': Decimal('1.00'),  # 1 point per dollar
                'minimum_purchase_amount': Decimal('10.00'),
                'is_active': True,
                'valid_from': now,
                'valid_until': future,
                'created_by': admin_user
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f'Created purchase rule: {purchase_rule.name}'))
        else:
            self.stdout.write(f'Purchase rule already exists: {purchase_rule.name}')

        # Signup bonus rule
        signup_rule, created = RewardPointsRule.objects.get_or_create(
            rule_type='signup',
            name='Welcome Bonus',
            defaults={
                'fixed_points': 100,  # 100 points for signing up
                'is_active': True,
                'valid_from': now,
                'valid_until': future,
                'max_uses_per_user': 1,
                'created_by': admin_user
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f'Created signup rule: {signup_rule.name}'))
        else:
            self.stdout.write(f'Signup rule already exists: {signup_rule.name}')

        # Review bonus rule
        review_rule, created = RewardPointsRule.objects.get_or_create(
            rule_type='review',
            name='Product Review Bonus',
            defaults={
                'fixed_points': 25,  # 25 points per review
                'is_active': True,
                'valid_from': now,
                'valid_until': future,
                'max_uses_per_user': 10,  # Max 10 reviews per user
                'created_by': admin_user
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f'Created review rule: {review_rule.name}'))
        else:
            self.stdout.write(f'Review rule already exists: {review_rule.name}')

        # Referral bonus rule
        referral_rule, created = RewardPointsRule.objects.get_or_create(
            rule_type='referral',
            name='Referral Bonus',
            defaults={
                'fixed_points': 200,  # 200 points for referrals
                'is_active': True,
                'valid_from': now,
                'valid_until': future,
                'created_by': admin_user
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f'Created referral rule: {referral_rule.name}'))
        else:
            self.stdout.write(f'Referral rule already exists: {referral_rule.name}')

        # Birthday bonus rule
        birthday_rule, created = RewardPointsRule.objects.get_or_create(
            rule_type='birthday',
            name='Birthday Bonus',
            defaults={
                'fixed_points': 150,  # 150 points for birthday
                'is_active': True,
                'valid_from': now,
                'valid_until': future,
                'max_uses_per_user': 1,  # Once per year
                'created_by': admin_user
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f'Created birthday rule: {birthday_rule.name}'))
        else:
            self.stdout.write(f'Birthday rule already exists: {birthday_rule.name}')

        self.stdout.write(self.style.SUCCESS('Reward rules setup completed!'))
