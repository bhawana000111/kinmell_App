from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils import timezone

from .models import (
    ViolationType, TraderViolation, TraderWarning,
    TraderSuspension, ViolationAppeal
)
from .services import ViolationService


@admin.register(ViolationType)
class ViolationTypeAdmin(admin.ModelAdmin):
    list_display = ['name', 'severity', 'warning_threshold', 'suspension_threshold', 'suspension_days', 'is_active']
    list_filter = ['severity', 'is_active', 'is_auto_detectable']
    search_fields = ['name', 'description']
    readonly_fields = ['created_at', 'updated_at']

    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'description', 'severity', 'is_active')
        }),
        ('Enforcement Thresholds', {
            'fields': ('warning_threshold', 'suspension_threshold', 'suspension_days')
        }),
        ('Auto-Detection', {
            'fields': ('is_auto_detectable', 'detection_criteria'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(TraderViolation)
class TraderViolationAdmin(admin.ModelAdmin):
    list_display = ['trader', 'violation_type', 'title', 'status', 'severity_display', 'occurred_at', 'reported_at']
    list_filter = ['status', 'violation_type__severity', 'detected_automatically', 'occurred_at']
    search_fields = ['trader__username', 'title', 'description']
    readonly_fields = ['reported_at', 'detection_score']
    date_hierarchy = 'occurred_at'

    def severity_display(self, obj):
        severity = obj.get_severity()
        colors = {
            'low': 'green',
            'medium': 'orange',
            'high': 'red',
            'critical': 'darkred'
        }
        return format_html(
            '<span style="color: {};">{}</span>',
            colors.get(severity, 'black'),
            severity.upper()
        )
    severity_display.short_description = 'Severity'

    fieldsets = (
        ('Violation Details', {
            'fields': ('trader', 'violation_type', 'title', 'description', 'status')
        }),
        ('Evidence & References', {
            'fields': ('evidence', 'order', 'product', 'reference_url')
        }),
        ('Detection Information', {
            'fields': ('detected_automatically', 'detection_score', 'occurred_at', 'reported_at'),
            'classes': ('collapse',)
        }),
        ('Review Information', {
            'fields': ('reviewed_by', 'reviewed_at', 'review_notes', 'resolved_at'),
            'classes': ('collapse',)
        }),
    )

    actions = ['confirm_violations', 'dismiss_violations']

    def confirm_violations(self, request, queryset):
        confirmed_count = 0
        for violation in queryset.filter(status='pending'):
            if ViolationService.confirm_violation(violation.id, request.user):
                confirmed_count += 1

        self.message_user(request, f'{confirmed_count} violations confirmed.')
    confirm_violations.short_description = 'Confirm selected violations'

    def dismiss_violations(self, request, queryset):
        dismissed_count = 0
        for violation in queryset.filter(status='pending'):
            if ViolationService.dismiss_violation(violation.id, request.user):
                dismissed_count += 1

        self.message_user(request, f'{dismissed_count} violations dismissed.')
    dismiss_violations.short_description = 'Dismiss selected violations'


@admin.register(TraderWarning)
class TraderWarningAdmin(admin.ModelAdmin):
    list_display = ['trader', 'warning_type', 'title', 'is_acknowledged', 'issued_at']
    list_filter = ['warning_type', 'is_acknowledged', 'issued_at']
    search_fields = ['trader__username', 'title', 'message']
    readonly_fields = ['issued_at', 'acknowledged_at']
    filter_horizontal = ['violations']

    fieldsets = (
        ('Warning Details', {
            'fields': ('trader', 'warning_type', 'title', 'message')
        }),
        ('Related Violations', {
            'fields': ('violations',)
        }),
        ('Acknowledgment', {
            'fields': ('is_acknowledged', 'acknowledged_at')
        }),
        ('Metadata', {
            'fields': ('issued_by', 'issued_at', 'expires_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(TraderSuspension)
class TraderSuspensionAdmin(admin.ModelAdmin):
    list_display = ['trader', 'suspension_type', 'status', 'starts_at', 'ends_at', 'is_active_display']
    list_filter = ['suspension_type', 'status', 'starts_at']
    search_fields = ['trader__username', 'reason']
    readonly_fields = ['issued_at', 'lifted_at']
    filter_horizontal = ['violations', 'warnings']

    def is_active_display(self, obj):
        if obj.is_active():
            return format_html('<span style="color: red;">Active</span>')
        else:
            return format_html('<span style="color: green;">Inactive</span>')
    is_active_display.short_description = 'Status'

    fieldsets = (
        ('Suspension Details', {
            'fields': ('trader', 'suspension_type', 'status', 'reason')
        }),
        ('Duration', {
            'fields': ('starts_at', 'ends_at')
        }),
        ('Restrictions', {
            'fields': ('can_login', 'can_list_products', 'can_process_orders', 'can_receive_payments')
        }),
        ('Related Records', {
            'fields': ('violations', 'warnings'),
            'classes': ('collapse',)
        }),
        ('Metadata', {
            'fields': ('issued_by', 'issued_at', 'lifted_by', 'lifted_at', 'lift_reason'),
            'classes': ('collapse',)
        }),
    )


@admin.register(ViolationAppeal)
class ViolationAppealAdmin(admin.ModelAdmin):
    list_display = ['trader', 'appeal_type_display', 'status', 'submitted_at', 'reviewed_at']
    list_filter = ['status', 'submitted_at']
    search_fields = ['trader__username', 'reason']
    readonly_fields = ['submitted_at', 'reviewed_at', 'resolved_at']

    def appeal_type_display(self, obj):
        if obj.violation:
            return f"Violation: {obj.violation.title}"
        elif obj.suspension:
            return f"Suspension: {obj.suspension.suspension_type}"
        return "Unknown"
    appeal_type_display.short_description = 'Appeal Type'

    fieldsets = (
        ('Appeal Details', {
            'fields': ('trader', 'violation', 'suspension', 'status')
        }),
        ('Appeal Content', {
            'fields': ('reason', 'evidence')
        }),
        ('Review Information', {
            'fields': ('reviewed_by', 'reviewed_at', 'review_decision', 'resolved_at'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('submitted_at',),
            'classes': ('collapse',)
        }),
    )
