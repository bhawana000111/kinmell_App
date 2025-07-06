from django.urls import path
from . import views

app_name = 'reviews'

urlpatterns = [
    # Product Reviews
    path('products/<uuid:product_id>/reviews/', views.ProductReviewListView.as_view(), name='product-reviews'),
    path('products/<uuid:product_id>/reviews/summary/', views.product_review_summary, name='product-review-summary'),
    path('products/<uuid:product_id>/can-review/', views.can_review_product, name='can-review-product'),
    
    # Review Management
    path('create/', views.ReviewCreateView.as_view(), name='review-create'),
    path('<uuid:pk>/', views.ReviewDetailView.as_view(), name='review-detail'),
    path('my-reviews/', views.MyReviewsView.as_view(), name='my-reviews'),
    path('<uuid:review_id>/helpfulness/', views.review_helpfulness, name='review-helpfulness'),
    
    # Product Questions & Answers
    path('products/<uuid:product_id>/questions/', views.ProductQuestionListView.as_view(), name='product-questions'),
    path('questions/create/', views.QuestionCreateView.as_view(), name='question-create'),
    path('questions/<uuid:pk>/', views.QuestionDetailView.as_view(), name='question-detail'),
    path('questions/<uuid:question_id>/answers/create/', views.AnswerCreateView.as_view(), name='answer-create'),
    path('answers/<uuid:pk>/', views.AnswerDetailView.as_view(), name='answer-detail'),
    path('answers/<uuid:answer_id>/helpfulness/', views.answer_helpfulness, name='answer-helpfulness'),
    
    # User's Questions & Answers
    path('my-questions/', views.MyQuestionsView.as_view(), name='my-questions'),
    path('my-answers/', views.MyAnswersView.as_view(), name='my-answers'),
]
