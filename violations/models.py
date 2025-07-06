import uuid
from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator


class ViolationType(models.Model):
    """
    Types of violations that can be committed by traders
    """
    SEVERITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200, unique=True)
    description = models.TextField()
    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES, default='medium')

    # Penalty settings
    warning_threshold = models.PositiveIntegerField(default=1, help_text='Number of violations before warning')
    suspension_threshold = models.PositiveIntegerField(default=3, help_text='Number of violations before suspension')
    suspension_days = models.PositiveIntegerField(default=7, help_text='Days of suspension')

    # Auto-detection settings
    is_auto_detectable = models.BooleanField(default=False)
    detection_criteria = models.JSONField(blank=True, null=True, help_text='Criteria for auto-detection')

    # Status
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'violation_types'
        ordering = ['severity', 'name']

    def __str__(self):
        return f"{self.name} ({self.get_severity_display()})"


class TraderViolation(models.Model):
    """
    Individual violation instances for traders
    """
    STATUS_CHOICES = [
        ('pending', 'Pending Review'),
        ('confirmed', 'Confirmed'),
        ('dismissed', 'Dismissed'),
        ('appealed', 'Under Appeal'),
        ('resolved', 'Resolved'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    trader = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                              related_name='violations', limit_choices_to={'role': 'trader'})
    violation_type = models.ForeignKey(ViolationType, on_delete=models.CASCADE, related_name='violations')

    # Violation details
    title = models.CharField(max_length=300)
    description = models.TextField()
    evidence = models.TextField(blank=True, help_text='Evidence or proof of violation')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')

    # Reference information
    order = models.ForeignKey('orders.Order', on_delete=models.SET_NULL, null=True, blank=True,
                             related_name='violations')
    product = models.ForeignKey('products.Product', on_delete=models.SET_NULL, null=True, blank=True,
                               related_name='violations')
    reference_url = models.URLField(blank=True, help_text='URL to related content')

    # Detection method
    detected_automatically = models.BooleanField(default=False)
    detection_score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True,
                                        validators=[MinValueValidator(0), MaxValueValidator(100)])

    # Review information
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                   null=True, blank=True, related_name='reviewed_violations')
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_notes = models.TextField(blank=True)

    # Timestamps
    occurred_at = models.DateTimeField(help_text='When the violation occurred')
    reported_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'trader_violations'
        ordering = ['-occurred_at']

    def __str__(self):
        return f"{self.trader.username} - {self.title}"

    def get_severity(self):
        return self.violation_type.severity

    def is_critical(self):
        return self.violation_type.severity == 'critical'


class TraderWarning(models.Model):
    """
    Formal warnings issued to traders
    """
    WARNING_TYPES = [
        ('first_warning', 'First Warning'),
        ('second_warning', 'Second Warning'),
        ('final_warning', 'Final Warning'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    trader = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                              related_name='warnings', limit_choices_to={'role': 'trader'})
    warning_type = models.CharField(max_length=20, choices=WARNING_TYPES)

    # Warning details
    title = models.CharField(max_length=300)
    message = models.TextField()
    violations = models.ManyToManyField(TraderViolation, related_name='warnings')

    # Status
    is_acknowledged = models.BooleanField(default=False)
    acknowledged_at = models.DateTimeField(null=True, blank=True)

    # Metadata
    issued_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                 related_name='issued_warnings')
    issued_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'trader_warnings'
        ordering = ['-issued_at']

    def __str__(self):
        return f"{self.trader.username} - {self.get_warning_type_display()}"


class TraderSuspension(models.Model):
    """
    Account suspensions for traders
    """
    SUSPENSION_TYPES = [
        ('temporary', 'Temporary Suspension'),
        ('permanent', 'Permanent Ban'),
        ('probation', 'Probationary Period'),
    ]

    STATUS_CHOICES = [
        ('active', 'Active'),
        ('lifted', 'Lifted'),
        ('expired', 'Expired'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    trader = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                              related_name='suspensions', limit_choices_to={'role': 'trader'})
    suspension_type = models.CharField(max_length=20, choices=SUSPENSION_TYPES, default='temporary')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')

    # Suspension details
    reason = models.TextField()
    violations = models.ManyToManyField(TraderViolation, related_name='suspensions')
    warnings = models.ManyToManyField(TraderWarning, related_name='suspensions')

    # Duration
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField(null=True, blank=True, help_text='Null for permanent bans')

    # Restrictions
    can_login = models.BooleanField(default=False)
    can_list_products = models.BooleanField(default=False)
    can_process_orders = models.BooleanField(default=False)
    can_receive_payments = models.BooleanField(default=False)

    # Metadata
    issued_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                 related_name='issued_suspensions')
    issued_at = models.DateTimeField(auto_now_add=True)
    lifted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                 null=True, blank=True, related_name='lifted_suspensions')
    lifted_at = models.DateTimeField(null=True, blank=True)
    lift_reason = models.TextField(blank=True)

    class Meta:
        db_table = 'trader_suspensions'
        ordering = ['-issued_at']

    def __str__(self):
        return f"{self.trader.username} - {self.get_suspension_type_display()}"

    def is_active(self):
        from django.utils import timezone
        now = timezone.now()
        return (
            self.status == 'active' and
            self.starts_at <= now and
            (self.ends_at is None or now <= self.ends_at)
        )


class ViolationAppeal(models.Model):
    """
    Appeals submitted by traders for violations or suspensions
    """
    STATUS_CHOICES = [
        ('pending', 'Pending Review'),
        ('under_review', 'Under Review'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
        ('withdrawn', 'Withdrawn'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    trader = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                              related_name='appeals', limit_choices_to={'role': 'trader'})

    # What is being appealed
    violation = models.ForeignKey(TraderViolation, on_delete=models.CASCADE, null=True, blank=True,
                                 related_name='appeals')
    suspension = models.ForeignKey(TraderSuspension, on_delete=models.CASCADE, null=True, blank=True,
                                  related_name='appeals')

    # Appeal details
    reason = models.TextField(help_text='Reason for appeal')
    evidence = models.TextField(blank=True, help_text='Supporting evidence')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')

    # Review information
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                                   null=True, blank=True, related_name='reviewed_appeals')
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_decision = models.TextField(blank=True)

    # Timestamps
    submitted_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'violation_appeals'
        ordering = ['-submitted_at']

    def __str__(self):
        appeal_type = 'Violation' if self.violation else 'Suspension'
        return f"{self.trader.username} - {appeal_type} Appeal"
