from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from community import views as community_views
from maps import views as map_views
from moderation import views as mod_views


@api_view(['GET'])
@permission_classes([AllowAny])
def health_check(request):
    return Response({'status': 'ok', 'campus': 'CUCEK Pulincunnu, CUSAT'})


urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/health/', health_check, name='api-health'),
    path('api/auth/', include('accounts.urls')),
    path('api/hostels/', include('hostels.urls')),
    path('api/marketplace/', include('marketplace.urls')),
    path('api/deals/', include('marketplace.urls')),
    path('api/events/', include('events.urls')),
    path('api/maps/', include('maps.urls')),
    path('api/places/', map_views.BusinessListCreateView.as_view(), name='places-alias'),
    path('api/recommendations/', include('recommendations.urls')),
    path('api/community/', include('community.urls')),
    path('api/moderation/', include('moderation.urls')),
    # SRS Section 4.3 & FR-52/54/55 top-level endpoints
    path('api/search/', community_views.unified_search, name='unified-search'),
    path('api/saved/', community_views.saved_items_view, name='saved-items'),
    path('api/saved/<int:pk>/', community_views.saved_item_delete, name='saved-item-delete'),
    path('api/saved-searches/', community_views.saved_searches_list_create, name='saved-searches'),
    path('api/saved-searches/<int:pk>/', community_views.saved_search_delete, name='saved-search-delete'),
    path('api/reports/', mod_views.reports_list_create, name='reports-alias'),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
