from rest_framework import generics, status, serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from django.shortcuts import get_object_or_404
from django.db.models import Avg, Count, Q
from .models import Review, ReviewImage, ReviewHelpfulness, Question, Answer, AnswerHelpfulness
from products.models import Product
from .serializers import (
    ReviewSerializer, ReviewCreateSerializer, QuestionSerializer, 
    AnswerSerializer, QuestionWithAnswersSerializer, ProductReviewSummarySerializer,
    ReviewHelpfulnessSerializer, AnswerHelpfulnessSerializer
)


class ProductReviewListView(generics.ListAPIView):
    """List reviews for a specific product"""
    serializer_class = ReviewSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        product_id = self.kwargs['product_id']
        return Review.objects.filter(
            product_id=product_id,
            is_approved=True
        ).select_related('user').prefetch_related('images').order_by('-created_at')


class ReviewCreateView(generics.CreateAPIView):
    """Create a new review"""
    serializer_class = ReviewCreateSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        # Check if user already reviewed this product
        product = serializer.validated_data['product']
        if Review.objects.filter(user=self.request.user, product=product).exists():
            raise serializers.ValidationError("You have already reviewed this product")
        
        serializer.save(user=self.request.user)


class ReviewDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, delete review (owner only)"""
    serializer_class = ReviewSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Review.objects.filter(user=self.request.user)


class MyReviewsView(generics.ListAPIView):
    """List current user's reviews"""
    serializer_class = ReviewSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Review.objects.filter(user=self.request.user).order_by('-created_at')


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def review_helpfulness(request, review_id):
    """Vote on review helpfulness"""
    review = get_object_or_404(Review, id=review_id, is_approved=True)
    
    serializer = ReviewHelpfulnessSerializer(
        data=request.data,
        context={'review_id': review_id, 'request': request}
    )
    
    if serializer.is_valid():
        serializer.save()
        
        # Return updated counts
        review.refresh_from_db()
        return Response({
            'helpful_count': review.helpful_count,
            'not_helpful_count': review.not_helpful_count,
            'user_vote': serializer.validated_data['is_helpful']
        })
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
def product_review_summary(request, product_id):
    """Get review summary for a product"""
    product = get_object_or_404(Product, id=product_id)
    
    reviews = Review.objects.filter(product=product, is_approved=True)
    
    if not reviews.exists():
        return Response({
            'total_reviews': 0,
            'average_rating': 0,
            'rating_distribution': {str(i): 0 for i in range(1, 6)},
            'verified_purchase_percentage': 0
        })
    
    # Calculate statistics
    total_reviews = reviews.count()
    average_rating = reviews.aggregate(avg=Avg('rating'))['avg'] or 0
    
    # Rating distribution
    rating_distribution = {}
    for i in range(1, 6):
        count = reviews.filter(rating=i).count()
        rating_distribution[str(i)] = count
    
    # Verified purchase percentage
    verified_count = reviews.filter(is_verified_purchase=True).count()
    verified_percentage = (verified_count / total_reviews * 100) if total_reviews > 0 else 0
    
    data = {
        'total_reviews': total_reviews,
        'average_rating': round(average_rating, 2),
        'rating_distribution': rating_distribution,
        'verified_purchase_percentage': round(verified_percentage, 2)
    }
    
    return Response(data)


class ProductQuestionListView(generics.ListAPIView):
    """List questions for a specific product"""
    serializer_class = QuestionWithAnswersSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]

    def get_queryset(self):
        product_id = self.kwargs['product_id']
        return Question.objects.filter(
            product_id=product_id,
            is_approved=True
        ).select_related('user').prefetch_related(
            'answers__user'
        ).order_by('-created_at')


class QuestionCreateView(generics.CreateAPIView):
    """Create a new question"""
    serializer_class = QuestionSerializer
    permission_classes = [IsAuthenticated]


class QuestionDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, delete question (owner only)"""
    serializer_class = QuestionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Question.objects.filter(user=self.request.user)


class AnswerCreateView(generics.CreateAPIView):
    """Create a new answer"""
    serializer_class = AnswerSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        question_id = self.kwargs['question_id']
        question = get_object_or_404(Question, id=question_id, is_approved=True)
        serializer.save(question=question)


class AnswerDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, delete answer (owner only)"""
    serializer_class = AnswerSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Answer.objects.filter(user=self.request.user)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def answer_helpfulness(request, answer_id):
    """Vote on answer helpfulness (toggle)"""
    answer = get_object_or_404(Answer, id=answer_id, is_approved=True)
    
    serializer = AnswerHelpfulnessSerializer(
        data={},
        context={'answer_id': answer_id, 'request': request}
    )
    
    if serializer.is_valid():
        result = serializer.save()
        
        # Return updated count and user vote status
        answer.refresh_from_db()
        return Response({
            'helpful_count': answer.helpful_count,
            'user_voted': result is not None
        })
    
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


class MyQuestionsView(generics.ListAPIView):
    """List current user's questions"""
    serializer_class = QuestionWithAnswersSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Question.objects.filter(user=self.request.user).prefetch_related(
            'answers__user'
        ).order_by('-created_at')


class MyAnswersView(generics.ListAPIView):
    """List current user's answers"""
    serializer_class = AnswerSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Answer.objects.filter(user=self.request.user).select_related(
            'question__product'
        ).order_by('-created_at')


@api_view(['GET'])
def can_review_product(request, product_id):
    """Check if user can review a product"""
    if not request.user.is_authenticated:
        return Response({'can_review': False, 'reason': 'Not authenticated'})
    
    product = get_object_or_404(Product, id=product_id)
    
    # Check if already reviewed
    if Review.objects.filter(user=request.user, product=product).exists():
        return Response({'can_review': False, 'reason': 'Already reviewed'})
    
    # Check if purchased (optional - you might allow reviews without purchase)
    from orders.models import OrderItem
    has_purchased = OrderItem.objects.filter(
        order__user=request.user,
        product=product,
        order__status='delivered'
    ).exists()
    
    return Response({
        'can_review': True,
        'has_purchased': has_purchased
    })
