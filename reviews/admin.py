from django.contrib import admin
from django.utils.html import format_html
from .models import Review, ReviewImage, ReviewHelpfulness, Question, Answer, AnswerHelpfulness


class ReviewImageInline(admin.TabularInline):
    model = ReviewImage
    extra = 0
    fields = ['image', 'caption', 'image_preview']
    readonly_fields = ['image_preview']

    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" width="50" height="50" />', obj.image.url)
        return "No image"
    image_preview.short_description = 'Preview'


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = [
        'product', 'user', 'rating', 'title', 'is_verified_purchase', 
        'is_approved', 'helpful_count', 'created_at'
    ]
    list_filter = [
        'rating', 'is_verified_purchase', 'is_approved', 'created_at',
        'product__category'
    ]
    search_fields = ['product__title', 'user__username', 'title', 'content']
    readonly_fields = [
        'helpful_count', 'not_helpful_count', 'helpfulness_ratio', 
        'created_at', 'updated_at'
    ]
    inlines = [ReviewImageInline]
    list_editable = ['is_approved']
    date_hierarchy = 'created_at'

    fieldsets = (
        ('Review Information', {
            'fields': ('product', 'user', 'order_item', 'title', 'content', 'rating')
        }),
        ('Verification', {
            'fields': ('is_verified_purchase', 'is_approved', 'approved_at')
        }),
        ('Helpfulness', {
            'fields': ('helpful_count', 'not_helpful_count', 'helpfulness_ratio'),
            'classes': ('collapse',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )

    actions = ['approve_reviews', 'disapprove_reviews']

    def approve_reviews(self, request, queryset):
        from django.utils import timezone
        updated = 0
        for review in queryset.filter(is_approved=False):
            review.is_approved = True
            review.approved_at = timezone.now()
            review.save()
            updated += 1
        self.message_user(request, f'{updated} reviews approved.')
    approve_reviews.short_description = 'Approve selected reviews'

    def disapprove_reviews(self, request, queryset):
        updated = queryset.update(is_approved=False, approved_at=None)
        self.message_user(request, f'{updated} reviews disapproved.')
    disapprove_reviews.short_description = 'Disapprove selected reviews'


@admin.register(ReviewImage)
class ReviewImageAdmin(admin.ModelAdmin):
    list_display = ['review', 'image_preview', 'caption', 'created_at']
    search_fields = ['review__title', 'caption']
    readonly_fields = ['image_preview', 'created_at']

    def image_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" width="100" height="100" />', obj.image.url)
        return "No image"
    image_preview.short_description = 'Preview'


@admin.register(ReviewHelpfulness)
class ReviewHelpfulnessAdmin(admin.ModelAdmin):
    list_display = ['review', 'user', 'is_helpful', 'created_at']
    list_filter = ['is_helpful', 'created_at']
    search_fields = ['review__title', 'user__username']
    readonly_fields = ['created_at']

    def has_add_permission(self, request):
        return False


class AnswerInline(admin.TabularInline):
    model = Answer
    extra = 0
    fields = ['user', 'answer', 'is_seller_answer', 'is_approved', 'helpful_count']
    readonly_fields = ['helpful_count']


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    list_display = ['product', 'user', 'question_preview', 'answer_count', 'is_approved', 'created_at']
    list_filter = ['is_approved', 'created_at', 'product__category']
    search_fields = ['product__title', 'user__username', 'question']
    readonly_fields = ['answer_count', 'created_at', 'updated_at']
    inlines = [AnswerInline]
    list_editable = ['is_approved']

    def question_preview(self, obj):
        return obj.question[:50] + "..." if len(obj.question) > 50 else obj.question
    question_preview.short_description = 'Question'

    actions = ['approve_questions', 'disapprove_questions']

    def approve_questions(self, request, queryset):
        updated = queryset.update(is_approved=True)
        self.message_user(request, f'{updated} questions approved.')
    approve_questions.short_description = 'Approve selected questions'

    def disapprove_questions(self, request, queryset):
        updated = queryset.update(is_approved=False)
        self.message_user(request, f'{updated} questions disapproved.')
    disapprove_questions.short_description = 'Disapprove selected questions'


@admin.register(Answer)
class AnswerAdmin(admin.ModelAdmin):
    list_display = [
        'question_preview', 'user', 'answer_preview', 'is_seller_answer', 
        'is_approved', 'helpful_count', 'created_at'
    ]
    list_filter = ['is_seller_answer', 'is_approved', 'created_at']
    search_fields = ['question__question', 'user__username', 'answer']
    readonly_fields = ['helpful_count', 'created_at', 'updated_at']
    list_editable = ['is_approved']

    def question_preview(self, obj):
        return obj.question.question[:30] + "..." if len(obj.question.question) > 30 else obj.question.question
    question_preview.short_description = 'Question'

    def answer_preview(self, obj):
        return obj.answer[:50] + "..." if len(obj.answer) > 50 else obj.answer
    answer_preview.short_description = 'Answer'

    actions = ['approve_answers', 'disapprove_answers', 'mark_as_seller_answer']

    def approve_answers(self, request, queryset):
        updated = queryset.update(is_approved=True)
        self.message_user(request, f'{updated} answers approved.')
    approve_answers.short_description = 'Approve selected answers'

    def disapprove_answers(self, request, queryset):
        updated = queryset.update(is_approved=False)
        self.message_user(request, f'{updated} answers disapproved.')
    disapprove_answers.short_description = 'Disapprove selected answers'

    def mark_as_seller_answer(self, request, queryset):
        updated = queryset.update(is_seller_answer=True)
        self.message_user(request, f'{updated} answers marked as seller answers.')
    mark_as_seller_answer.short_description = 'Mark as seller answer'


@admin.register(AnswerHelpfulness)
class AnswerHelpfulnessAdmin(admin.ModelAdmin):
    list_display = ['answer', 'user', 'created_at']
    search_fields = ['answer__answer', 'user__username']
    readonly_fields = ['created_at']

    def has_add_permission(self, request):
        return False
