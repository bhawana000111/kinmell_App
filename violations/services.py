from django.utils import timezone
from django.db import transaction, models
from django.contrib.auth import get_user_model
from datetime import timedelta
import logging

from .models import (
    ViolationType, TraderViolation, TraderWarning, 
    TraderSuspension, ViolationAppeal
)

logger = logging.getLogger(__name__)
User = get_user_model()


class ViolationService:
    """
    Service for managing trader violations and enforcement
    """
    
    @staticmethod
    def report_violation(trader, violation_type, title, description, **kwargs):
        """
        Report a new violation for a trader
        """
        try:
            with transaction.atomic():
                # Create violation record
                violation = TraderViolation.objects.create(
                    trader=trader,
                    violation_type=violation_type,
                    title=title,
                    description=description,
                    evidence=kwargs.get('evidence', ''),
                    order=kwargs.get('order'),
                    product=kwargs.get('product'),
                    reference_url=kwargs.get('reference_url', ''),
                    detected_automatically=kwargs.get('detected_automatically', False),
                    detection_score=kwargs.get('detection_score'),
                    occurred_at=kwargs.get('occurred_at', timezone.now())
                )
                
                # Check if automatic enforcement should be triggered
                ViolationService._check_enforcement_thresholds(trader, violation_type)
                
                logger.info(f"Violation reported for trader {trader.username}: {title}")
                return violation
                
        except Exception as e:
            logger.error(f"Error reporting violation: {str(e)}")
            return None
    
    @staticmethod
    def _check_enforcement_thresholds(trader, violation_type):
        """
        Check if trader has exceeded violation thresholds and take action
        """
        try:
            # Count confirmed violations of this type
            violation_count = TraderViolation.objects.filter(
                trader=trader,
                violation_type=violation_type,
                status='confirmed'
            ).count()
            
            # Check warning threshold
            if violation_count >= violation_type.warning_threshold:
                ViolationService._issue_warning(trader, violation_type, violation_count)
            
            # Check suspension threshold
            if violation_count >= violation_type.suspension_threshold:
                ViolationService._issue_suspension(trader, violation_type, violation_count)
                
        except Exception as e:
            logger.error(f"Error checking enforcement thresholds: {str(e)}")
    
    @staticmethod
    def _issue_warning(trader, violation_type, violation_count):
        """
        Issue appropriate warning based on violation count
        """
        try:
            # Determine warning type
            existing_warnings = TraderWarning.objects.filter(trader=trader).count()
            
            if existing_warnings == 0:
                warning_type = 'first_warning'
            elif existing_warnings == 1:
                warning_type = 'second_warning'
            else:
                warning_type = 'final_warning'
            
            # Create warning
            warning = TraderWarning.objects.create(
                trader=trader,
                warning_type=warning_type,
                title=f"Warning: {violation_type.name}",
                message=f"You have received a {warning_type.replace('_', ' ')} for {violation_type.name}. "
                       f"Total violations of this type: {violation_count}. "
                       f"Please review our policies to avoid further violations.",
                issued_by=User.objects.filter(is_superuser=True).first()
            )
            
            # Link recent violations to this warning
            recent_violations = TraderViolation.objects.filter(
                trader=trader,
                violation_type=violation_type,
                status='confirmed'
            )[:3]
            
            warning.violations.set(recent_violations)
            
            logger.info(f"Issued {warning_type} to trader {trader.username}")
            return warning
            
        except Exception as e:
            logger.error(f"Error issuing warning: {str(e)}")
            return None
    
    @staticmethod
    def _issue_suspension(trader, violation_type, violation_count):
        """
        Issue suspension for repeated violations
        """
        try:
            # Check if trader is already suspended
            active_suspension = TraderSuspension.objects.filter(
                trader=trader,
                status='active',
                starts_at__lte=timezone.now()
            ).filter(
                models.Q(ends_at__isnull=True) | models.Q(ends_at__gte=timezone.now())
            ).first()
            
            if active_suspension:
                logger.info(f"Trader {trader.username} already suspended")
                return active_suspension
            
            # Determine suspension duration
            suspension_days = violation_type.suspension_days
            if violation_count > violation_type.suspension_threshold + 2:
                suspension_days *= 2  # Double suspension for repeat offenders
            
            starts_at = timezone.now()
            ends_at = starts_at + timedelta(days=suspension_days)
            
            # Create suspension
            suspension = TraderSuspension.objects.create(
                trader=trader,
                suspension_type='temporary',
                reason=f"Repeated violations of {violation_type.name}. "
                      f"Total violations: {violation_count}",
                starts_at=starts_at,
                ends_at=ends_at,
                can_login=True,  # Can login but with restrictions
                can_list_products=False,
                can_process_orders=False,
                can_receive_payments=False,
                issued_by=User.objects.filter(is_superuser=True).first()
            )
            
            # Link violations and warnings
            recent_violations = TraderViolation.objects.filter(
                trader=trader,
                violation_type=violation_type,
                status='confirmed'
            )[:5]
            
            recent_warnings = TraderWarning.objects.filter(trader=trader)[:3]
            
            suspension.violations.set(recent_violations)
            suspension.warnings.set(recent_warnings)
            
            logger.info(f"Suspended trader {trader.username} for {suspension_days} days")
            return suspension
            
        except Exception as e:
            logger.error(f"Error issuing suspension: {str(e)}")
            return None
    
    @staticmethod
    def confirm_violation(violation_id, reviewed_by, review_notes=""):
        """
        Confirm a pending violation
        """
        try:
            violation = TraderViolation.objects.get(id=violation_id)
            violation.status = 'confirmed'
            violation.reviewed_by = reviewed_by
            violation.reviewed_at = timezone.now()
            violation.review_notes = review_notes
            violation.save()
            
            # Trigger enforcement check
            ViolationService._check_enforcement_thresholds(
                violation.trader, 
                violation.violation_type
            )
            
            logger.info(f"Violation {violation_id} confirmed by {reviewed_by.username}")
            return violation
            
        except TraderViolation.DoesNotExist:
            logger.error(f"Violation {violation_id} not found")
            return None
        except Exception as e:
            logger.error(f"Error confirming violation: {str(e)}")
            return None
    
    @staticmethod
    def dismiss_violation(violation_id, reviewed_by, review_notes=""):
        """
        Dismiss a violation as invalid
        """
        try:
            violation = TraderViolation.objects.get(id=violation_id)
            violation.status = 'dismissed'
            violation.reviewed_by = reviewed_by
            violation.reviewed_at = timezone.now()
            violation.review_notes = review_notes
            violation.resolved_at = timezone.now()
            violation.save()
            
            logger.info(f"Violation {violation_id} dismissed by {reviewed_by.username}")
            return violation
            
        except TraderViolation.DoesNotExist:
            logger.error(f"Violation {violation_id} not found")
            return None
        except Exception as e:
            logger.error(f"Error dismissing violation: {str(e)}")
            return None
    
    @staticmethod
    def submit_appeal(trader, violation=None, suspension=None, reason="", evidence=""):
        """
        Submit an appeal for a violation or suspension
        """
        try:
            appeal = ViolationAppeal.objects.create(
                trader=trader,
                violation=violation,
                suspension=suspension,
                reason=reason,
                evidence=evidence
            )
            
            # Update violation/suspension status
            if violation:
                violation.status = 'appealed'
                violation.save()
            
            logger.info(f"Appeal submitted by trader {trader.username}")
            return appeal
            
        except Exception as e:
            logger.error(f"Error submitting appeal: {str(e)}")
            return None
    
    @staticmethod
    def get_trader_violation_summary(trader):
        """
        Get comprehensive violation summary for a trader
        """
        try:
            violations = TraderViolation.objects.filter(trader=trader)
            warnings = TraderWarning.objects.filter(trader=trader)
            suspensions = TraderSuspension.objects.filter(trader=trader)
            appeals = ViolationAppeal.objects.filter(trader=trader)
            
            # Check current suspension status
            active_suspension = suspensions.filter(
                status='active',
                starts_at__lte=timezone.now()
            ).filter(
                models.Q(ends_at__isnull=True) | models.Q(ends_at__gte=timezone.now())
            ).first()
            
            return {
                'total_violations': violations.count(),
                'confirmed_violations': violations.filter(status='confirmed').count(),
                'pending_violations': violations.filter(status='pending').count(),
                'total_warnings': warnings.count(),
                'total_suspensions': suspensions.count(),
                'active_suspension': active_suspension,
                'total_appeals': appeals.count(),
                'pending_appeals': appeals.filter(status='pending').count(),
                'recent_violations': violations[:5],
                'recent_warnings': warnings[:3],
                'recent_suspensions': suspensions[:3]
            }
            
        except Exception as e:
            logger.error(f"Error getting violation summary: {str(e)}")
            return None
    
    @staticmethod
    def is_trader_suspended(trader):
        """
        Check if trader is currently suspended
        """
        try:
            active_suspension = TraderSuspension.objects.filter(
                trader=trader,
                status='active',
                starts_at__lte=timezone.now()
            ).filter(
                models.Q(ends_at__isnull=True) | models.Q(ends_at__gte=timezone.now())
            ).first()
            
            return active_suspension is not None
            
        except Exception as e:
            logger.error(f"Error checking suspension status: {str(e)}")
            return False
