from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import Review, ReviewImage, ReviewHelpfulness, Question, Answer, AnswerHelpfulness
from products.models import Product

User = get_user_model()


class ReviewImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReviewImage
        fields = ['id', 'image', 'caption', 'created_at']


class ReviewSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.username', read_only=True)
    images = ReviewImageSerializer(many=True, read_only=True)
    helpful_count = serializers.ReadOnlyField()
    not_helpful_count = serializers.ReadOnlyField()
    helpfulness_ratio = serializers.ReadOnlyField()
    user_helpfulness = serializers.SerializerMethodField()

    class Meta:
        model = Review
        fields = [
            'id', 'product', 'user_name', 'title', 'content', 'rating',
            'is_verified_purchase', 'is_approved', 'helpful_count',
            'not_helpful_count', 'helpfulness_ratio', 'user_helpfulness',
            'images', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'is_verified_purchase', 'is_approved', 'created_at', 'updated_at'
        ]

    def get_user_helpfulness(self, obj):
        """Get current user's helpfulness vote for this review"""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            helpfulness = ReviewHelpfulness.objects.filter(
                review=obj, user=request.user
            ).first()
            return helpfulness.is_helpful if helpfulness else None
        return None

    def validate_rating(self, value):
        if value < 1 or value > 5:
            raise serializers.ValidationError("Rating must be between 1 and 5")
        return value

    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        
        # Check if user has purchased this product
        from orders.models import OrderItem
        has_purchased = OrderItem.objects.filter(
            order__user=validated_data['user'],
            product=validated_data['product'],
            order__status='delivered'
        ).exists()
        
        validated_data['is_verified_purchase'] = has_purchased
        return super().create(validated_data)


class ReviewCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating reviews with images"""
    images = serializers.ListField(
        child=serializers.ImageField(),
        required=False,
        allow_empty=True,
        max_length=5
    )

    class Meta:
        model = Review
        fields = ['product', 'title', 'content', 'rating', 'images']

    def create(self, validated_data):
        images_data = validated_data.pop('images', [])
        review = super().create(validated_data)
        
        # Create review images
        for image_data in images_data:
            ReviewImage.objects.create(review=review, image=image_data)
        
        return review


class QuestionSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.username', read_only=True)
    answer_count = serializers.ReadOnlyField()

    class Meta:
        model = Question
        fields = [
            'id', 'product', 'user_name', 'question', 'answer_count',
            'is_approved', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'is_approved', 'created_at', 'updated_at']

    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        return super().create(validated_data)


class AnswerSerializer(serializers.ModelSerializer):
    user_name = serializers.CharField(source='user.username', read_only=True)
    helpful_count = serializers.ReadOnlyField()
    user_helpfulness = serializers.SerializerMethodField()

    class Meta:
        model = Answer
        fields = [
            'id', 'question', 'user_name', 'answer', 'is_seller_answer',
            'is_approved', 'helpful_count', 'user_helpfulness',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'is_seller_answer', 'is_approved', 'created_at', 'updated_at'
        ]

    def get_user_helpfulness(self, obj):
        """Get current user's helpfulness vote for this answer"""
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            helpfulness = AnswerHelpfulness.objects.filter(
                answer=obj, user=request.user
            ).first()
            return helpfulness is not None
        return False

    def create(self, validated_data):
        validated_data['user'] = self.context['request'].user
        
        # Check if user is the seller of the product
        question = validated_data['question']
        if question.product.seller == validated_data['user']:
            validated_data['is_seller_answer'] = True
        
        return super().create(validated_data)


class QuestionWithAnswersSerializer(QuestionSerializer):
    """Question serializer with answers included"""
    answers = AnswerSerializer(many=True, read_only=True)

    class Meta(QuestionSerializer.Meta):
        fields = QuestionSerializer.Meta.fields + ['answers']


class ProductReviewSummarySerializer(serializers.Serializer):
    """Serializer for product review summary"""
    total_reviews = serializers.IntegerField()
    average_rating = serializers.DecimalField(max_digits=3, decimal_places=2)
    rating_distribution = serializers.DictField()
    verified_purchase_percentage = serializers.DecimalField(max_digits=5, decimal_places=2)


class ReviewHelpfulnessSerializer(serializers.Serializer):
    """Serializer for review helpfulness voting"""
    is_helpful = serializers.BooleanField()

    def create(self, validated_data):
        review_id = self.context['review_id']
        user = self.context['request'].user
        
        helpfulness, created = ReviewHelpfulness.objects.update_or_create(
            review_id=review_id,
            user=user,
            defaults={'is_helpful': validated_data['is_helpful']}
        )
        return helpfulness


class AnswerHelpfulnessSerializer(serializers.Serializer):
    """Serializer for answer helpfulness voting"""
    
    def create(self, validated_data):
        answer_id = self.context['answer_id']
        user = self.context['request'].user
        
        helpfulness, created = AnswerHelpfulness.objects.get_or_create(
            answer_id=answer_id,
            user=user
        )
        
        if not created:
            # If already exists, remove it (toggle)
            helpfulness.delete()
            return None
        
        return helpfulness
