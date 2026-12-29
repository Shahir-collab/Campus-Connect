from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from campus_connect.permissions import IsOrganizerOrAdmin
from campus_connect.utils import is_admin_user
from community.utils import notify_user
from .models import Club, ClubMembership, Event, EventRegistration, FacultyMember, Notice
from .serializers import ClubSerializer, EventRegistrationSerializer, EventSerializer, FacultyMemberSerializer, NoticeSerializer


class EventListView(generics.ListCreateAPIView):
    serializer_class = EventSerializer

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsOrganizerOrAdmin()]
        return [AllowAny()]

    def get_queryset(self):
        p = self.request.query_params
        qs = Event.objects.filter(is_active=True)
        if not p.get('include_cancelled') == '1':
            qs = qs.filter(status='published')
        if p.get('include_past') != '1':
            qs = qs.filter(end_date__gte=timezone.now())

        if p.get('type') and p['type'] != 'all':
            qs = qs.filter(event_type=p['type'])
        if p.get('venue'):
            qs = qs.filter(venue__icontains=p['venue'])
        if p.get('organizer'):
            qs = qs.filter(Q(organizer_label__icontains=p['organizer']) | Q(organizer__username__icontains=p['organizer']))
        if p.get('search'):
            q = p['search'].strip()
            qs = qs.filter(Q(title__icontains=q) | Q(description__icontains=q) | Q(venue__icontains=q))
        if p.get('date_from'):
            qs = qs.filter(start_date__date__gte=p['date_from'])
        if p.get('date_to'):
            qs = qs.filter(start_date__date__lte=p['date_to'])
        return qs.order_by('start_date')

    def perform_create(self, serializer):
        serializer.save(organizer=self.request.user)


class EventDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Event.objects.filter(is_active=True)
    serializer_class = EventSerializer

    def get_permissions(self):
        if self.request.method in ('PUT', 'PATCH', 'DELETE'):
            return [IsOrganizerOrAdmin()]
        return [AllowAny()]

    def perform_update(self, serializer):
        obj = self.get_object()
        if not (is_admin_user(self.request.user) or obj.organizer_id == self.request.user.id):
            raise PermissionDenied('Only the organizer or admin can update this event.')
        serializer.save()

    def perform_destroy(self, instance):
        if not (is_admin_user(self.request.user) or instance.organizer_id == self.request.user.id):
            raise PermissionDenied('Only the organizer or admin can cancel this event.')
        instance.status = 'cancelled'
        instance.save(update_fields=['status'])


def _create_rsvp(user, event, note=''):
    if event.status != 'published':
        return Response({'error': 'Cannot register for a cancelled or draft event.'}, status=status.HTTP_400_BAD_REQUEST)

    existing = EventRegistration.objects.filter(user=user, event=event).first()
    if existing and existing.status == 'confirmed':
        return Response({'error': 'Already registered for this event.'}, status=status.HTTP_400_BAD_REQUEST)

    if event.max_participants and event.participant_count >= event.max_participants:
        return Response({'error': 'Event capacity is full.'}, status=status.HTTP_400_BAD_REQUEST)

    if existing:
        existing.status = 'confirmed'
        existing.note = note
        existing.save(update_fields=['status', 'note'])
        reg = existing
    else:
        reg = EventRegistration.objects.create(user=user, event=event, note=note)

    notify_user(user, 'event', f'RSVP Confirmed: {event.title}', f'{event.venue} • {event.start_date.strftime("%d %b %Y %H:%M")}')
    return Response({
        'message': 'Successfully registered for event.',
        'registration': EventRegistrationSerializer(reg).data,
    }, status=status.HTTP_201_CREATED)


@api_view(['POST', 'DELETE'])
@permission_classes([IsAuthenticated])
def event_rsvp(request, pk):
    """RSVP or cancel RSVP for an event (FR-32)."""
    event = get_object_or_404(Event, pk=pk, is_active=True)
    if request.method == 'POST':
        return _create_rsvp(request.user, event, request.data.get('note', ''))

    reg = get_object_or_404(EventRegistration, user=request.user, event=event)
    reg.status = 'cancelled'
    reg.save(update_fields=['status'])
    return Response({'message': 'Event registration cancelled.'})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def register_for_event(request):
    """Backwards-compatible event registration endpoint."""
    event_id = request.data.get('event_id')
    event = get_object_or_404(Event, pk=event_id, is_active=True)
    return _create_rsvp(request.user, event, request.data.get('note', ''))


class UserEventRegistrationsView(generics.ListAPIView):
    serializer_class = EventRegistrationSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return EventRegistration.objects.filter(user=self.request.user).order_by('-registration_date')


@api_view(['GET', 'POST'])
@permission_classes([AllowAny])
def notices_list_create(request):
    """Digital notice board for campus circulars & academic updates (FR-33, FR-35)."""
    if request.method == 'GET':
        qs = Notice.objects.filter(is_active=True)
        cat = request.query_params.get('category')
        if cat and cat != 'all':
            qs = qs.filter(category=cat)
        return Response(NoticeSerializer(qs, many=True).data)

    if not request.user.is_authenticated or not (is_admin_user(request.user) or request.user.user_type == 'event_organizer'):
        return Response({'error': 'Organizer or admin permissions required to publish notices.'}, status=status.HTTP_403_FORBIDDEN)

    serializer = NoticeSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    notice = serializer.save(author=request.user)
    return Response(NoticeSerializer(notice).data, status=status.HTTP_201_CREATED)


@api_view(['GET', 'POST'])
@permission_classes([AllowAny])
def clubs_list_create(request):
    """CUCEK student clubs & societies directory (FR-34)."""
    if request.method == 'GET':
        qs = Club.objects.all().order_by('name')
        return Response(ClubSerializer(qs, many=True, context={'request': request}).data)

    if not request.user.is_authenticated or not (is_admin_user(request.user) or request.user.user_type == 'event_organizer'):
        return Response({'error': 'Organizer or admin permissions required.'}, status=status.HTTP_403_FORBIDDEN)
    serializer = ClubSerializer(data=request.data, context={'request': request})
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    club = serializer.save()
    return Response(ClubSerializer(club, context={'request': request}).data, status=status.HTTP_201_CREATED)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def club_join(request, pk):
    club = get_object_or_404(Club, pk=pk)
    membership, created = ClubMembership.objects.get_or_create(
        club=club, user=request.user, defaults={'interest_note': request.data.get('interest_note', '')}
    )
    if not created:
        return Response({'message': f'You are already a member of {club.name}.'})
    return Response({'message': f'Joined {club.name}!', 'members_count': club.memberships.count()}, status=status.HTTP_201_CREATED)


@api_view(['GET'])
@permission_classes([AllowAny])
def faculty_list(request):
    """List CUCEK faculty members filterable by department or search query."""
    qs = FacultyMember.objects.all()
    dept = (request.query_params.get('department') or '').strip()
    q = (request.query_params.get('search') or '').strip()
    if dept and dept.lower() != 'all':
        qs = qs.filter(department__iexact=dept)
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(designation__icontains=q) | Q(department__icontains=q))
    departments = list(FacultyMember.objects.values_list('department', flat=True).distinct().order_by('department'))
    return Response({'departments': departments, 'count': qs.count(), 'results': FacultyMemberSerializer(qs, many=True).data})
