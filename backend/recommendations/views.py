from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from campus_connect.permissions import IsAdminRole
from hostels.models import HostelReview
from maps.models import PlaceReview
from .models import RecommendationFeedback, UserInteraction, UserPreference
from .serializers import RecommendationFeedbackSerializer, UserPreferenceSerializer
from .services import RecommendationService


@api_view(['GET'])
@permission_classes([AllowAny])
def get_recommendations(request):
    """Return explainable hostel, deal, and place recommendations with cold-start / opt-out fallback (FR-41 to FR-46)."""
    service = RecommendationService(request.user)
    user_lat = request.query_params.get('lat')
    user_lng = request.query_params.get('lng')

    hostel_data = service.get_hostel_recommendations(limit=5)
    deal_data = service.get_marketplace_recommendations(limit=5)
    place_data = service.get_business_recommendations(user_lat=user_lat, user_lng=user_lng, limit=5)

    return Response({
        'mode': hostel_data['mode'],
        'disclaimer': hostel_data['disclaimer'],
        'hostels': hostel_data['results'],
        'marketplace_items': deal_data['results'],
        'businesses': place_data['results'],
    })


@api_view(['GET'])
@permission_classes([AllowAny])
def get_recommendations_by_type(request, rec_type):
    """Type-specific recommendations endpoint matching SRS Section 4.3: /api/recommendations/{type}/."""
    service = RecommendationService(request.user)
    limit = int(request.query_params.get('limit') or 8)

    if rec_type in ('hostels', 'hostel'):
        return Response(service.get_hostel_recommendations(limit=limit))
    if rec_type in ('deals', 'marketplace', 'items'):
        return Response(service.get_marketplace_recommendations(limit=limit))
    if rec_type in ('places', 'businesses', 'local'):
        return Response(service.get_business_recommendations(
            user_lat=request.query_params.get('lat'),
            user_lng=request.query_params.get('lng'),
            limit=limit,
        ))
    return Response({'error': 'Type must be hostels, deals, or places.'}, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def track_interaction(request):
    """Track user interaction (skips behavioral tracking if user opted out of personalization)."""
    if request.user.personalization_opt_out:
        return Response({'message': 'Personalization opted out; interaction not stored.'})

    interaction_type = request.data.get('interaction_type')
    item_type = request.data.get('item_type')
    item_id = request.data.get('item_id')
    if not all([interaction_type, item_type, item_id]):
        return Response({'error': 'interaction_type, item_type, and item_id are required.'}, status=status.HTTP_400_BAD_REQUEST)

    UserInteraction.objects.create(
        user=request.user,
        interaction_type=interaction_type,
        item_type=item_type,
        item_id=int(item_id),
        metadata=request.data.get('metadata', {}),
    )
    return Response({'message': 'Interaction tracked.'})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def submit_feedback(request):
    """Record recommendation impression, click, save, or dismiss feedback (Section 6.1, FR-48)."""
    serializer = RecommendationFeedbackSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    mode = 'opted_out' if request.user.personalization_opt_out else (request.data.get('ranking_mode') or 'personalized')
    fb = serializer.save(user=request.user, ranking_mode=mode)
    return Response(RecommendationFeedbackSerializer(fb).data, status=status.HTTP_201_CREATED)


@api_view(['GET', 'PUT', 'PATCH'])
@permission_classes([IsAuthenticated])
def user_preferences(request):
    preferences, _ = UserPreference.objects.get_or_create(user=request.user)
    if request.method == 'GET':
        data = UserPreferenceSerializer(preferences).data
        data['personalization_opt_out'] = request.user.personalization_opt_out
        return Response(data)

    if 'personalization_opt_out' in request.data:
        request.user.personalization_opt_out = bool(request.data['personalization_opt_out'])
        request.user.save(update_fields=['personalization_opt_out'])

    serializer = UserPreferenceSerializer(preferences, data=request.data, partial=True)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    serializer.save()
    data = serializer.data
    data['personalization_opt_out'] = request.user.personalization_opt_out
    return Response(data)


@api_view(['GET'])
@permission_classes([AllowAny])
def sentiment_analysis(request):
    """Analyze sentiment & themes of hostel or place reviews while keeping original reviews visible (FR-44)."""
    hostel_id = request.query_params.get('hostel_id')
    place_id = request.query_params.get('place_id')
    if not hostel_id and not place_id:
        return Response({'error': 'hostel_id or place_id is required.'}, status=status.HTTP_400_BAD_REQUEST)

    if hostel_id:
        reviews = HostelReview.objects.filter(hostel_id=hostel_id, moderation_status='approved')
    else:
        reviews = PlaceReview.objects.filter(business_id=place_id, moderation_status='approved')

    service = RecommendationService(request.user)
    return Response(service.analyze_reviews(reviews))


@api_view(['GET'])
@permission_classes([IsAdminRole])
def monitor_recommendations(request):
    """Admin monitoring view for recommendation quality, feedback, freshness, and bias (FR-48)."""
    return Response(RecommendationService.monitoring_metrics())
