import re
from django.contrib.auth import get_user_model
from django.db.models import Q
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from events.models import Club, Event, Notice
from hostels.models import Hostel
from maps.models import BusSchedule, BusStop, Business, CampusFacility, Canteen, MenuItem
from marketplace.models import MarketplaceItem
from moderation.models import PlatformSetting
from .models import (
    DirectMessage, ForumComment, ForumPost, LostFoundClaim,
    LostFoundItem, Notification, RideParticipant, SavedItem,
    SavedSearch, SharedRide, UserBlock,
)
from .serializers import (
    DirectMessageSerializer, ForumCommentSerializer, ForumPostSerializer,
    LostFoundClaimSerializer, LostFoundItemSerializer, NotificationSerializer,
    SavedItemSerializer, SavedSearchSerializer, SharedRideSerializer,
)
from .utils import notify_user

User = get_user_model()


def _hydrate_saved_item(saved_obj):
    """Attach lightweight display metadata for a SavedItem without duplicating serializers."""
    t, item_id = saved_obj.item_type, saved_obj.item_id
    detail = None
    if t == 'hostel':
        obj = Hostel.objects.filter(id=item_id).first()
        if obj:
            detail = {
                'title': obj.name,
                'subtitle': f'{obj.area} • INR {int(obj.price_per_month)}/mo',
                'price': float(obj.price_per_month),
                'distance_km': float(obj.distance_km),
                'is_verified': obj.is_verified,
            }
    elif t == 'marketplace':
        obj = MarketplaceItem.objects.filter(id=item_id).first()
        if obj:
            detail = {
                'title': obj.title,
                'subtitle': f'{obj.get_category_display()} • INR {int(obj.price)}',
                'price': float(obj.price),
                'status': obj.status,
            }
    elif t == 'place':
        obj = Business.objects.filter(id=item_id).first()
        if obj:
            detail = {
                'title': obj.name,
                'subtitle': f'{obj.get_category_display()} • {obj.distance_km} km from CUCEK',
                'distance_km': obj.distance_km,
                'is_verified': obj.is_verified,
            }
    elif t == 'event':
        obj = Event.objects.filter(id=item_id).first()
        if obj:
            detail = {
                'title': obj.title,
                'subtitle': f'{obj.venue} • {obj.start_date.strftime("%d %b %Y")}',
                'start_date': obj.start_date.isoformat(),
                'venue': obj.venue,
            }
    data = SavedItemSerializer(saved_obj).data
    data['detail'] = detail
    return data


@api_view(['GET', 'POST', 'DELETE'])
@permission_classes([IsAuthenticated])
def saved_items_view(request):
    """List, add, or remove saved hostels, deals, places, and events (FR-52, AC-11)."""
    if request.method == 'GET':
        items = SavedItem.objects.filter(user=request.user)
        return Response([_hydrate_saved_item(item) for item in items])

    item_type = request.data.get('item_type') or request.query_params.get('item_type')
    item_id = request.data.get('item_id') or request.query_params.get('item_id')

    if request.method == 'POST':
        if item_type not in ('hostel', 'marketplace', 'place', 'event') or not item_id:
            return Response({'error': 'Valid item_type and item_id are required.'}, status=status.HTTP_400_BAD_REQUEST)
        saved, created = SavedItem.objects.get_or_create(
            user=request.user, item_type=item_type, item_id=int(item_id)
        )
        return Response(
            _hydrate_saved_item(saved),
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )

    # DELETE by item_type + item_id
    if not item_type or not item_id:
        return Response({'error': 'item_type and item_id are required.'}, status=status.HTTP_400_BAD_REQUEST)
    deleted, _ = SavedItem.objects.filter(user=request.user, item_type=item_type, item_id=int(item_id)).delete()
    if not deleted:
        return Response({'error': 'Saved item not found.'}, status=status.HTTP_404_NOT_FOUND)
    return Response({'message': 'Removed from saved items.'})


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def saved_item_delete(request, pk):
    """Remove a saved item by SavedItem id."""
    obj = get_object_or_404(SavedItem, pk=pk, user=request.user)
    obj.delete()
    return Response({'message': 'Removed from saved items.'})


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def saved_searches_list_create(request):
    """List or save reusable search queries with optional match notifications (FR-54)."""
    if request.method == 'GET':
        qs = SavedSearch.objects.filter(user=request.user)
        return Response(SavedSearchSerializer(qs, many=True).data)

    serializer = SavedSearchSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    saved_search = serializer.save(user=request.user)
    return Response(SavedSearchSerializer(saved_search).data, status=status.HTTP_201_CREATED)


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def saved_search_delete(request, pk):
    obj = get_object_or_404(SavedSearch, pk=pk, user=request.user)
    obj.delete()
    return Response({'message': 'Saved search deleted.'})


@api_view(['GET'])
@permission_classes([AllowAny])
def unified_search(request):
    """Single search across hostels, deals, local places, and events (FR-55)."""
    q = (request.query_params.get('q') or '').strip()
    if not q:
        return Response({'query': '', 'hostels': [], 'deals': [], 'places': [], 'events': []})

    hostels = Hostel.objects.filter(is_active=True).filter(
        Q(name__icontains=q) | Q(area__icontains=q) | Q(address__icontains=q) | Q(description__icontains=q)
    )[:10]
    deals = MarketplaceItem.objects.filter(status='available').filter(
        Q(title__icontains=q) | Q(description__icontains=q) | Q(category__icontains=q)
    )[:10]
    places = Business.objects.filter(is_active=True).filter(
        Q(name__icontains=q) | Q(category__icontains=q) | Q(description__icontains=q) | Q(address__icontains=q)
    )[:10]
    events = Event.objects.filter(is_active=True, status='published').filter(
        Q(title__icontains=q) | Q(description__icontains=q) | Q(venue__icontains=q) | Q(organizer_label__icontains=q)
    )[:10]

    return Response({
        'query': q,
        'hostels': [
            {'id': h.id, 'title': h.name, 'subtitle': f'{h.area} • INR {int(h.price_per_month)}/mo', 'distance_km': float(h.distance_km)}
            for h in hostels
        ],
        'deals': [
            {'id': d.id, 'title': d.title, 'subtitle': f'{d.get_category_display()} • INR {int(d.price)}', 'listing_type': d.listing_type}
            for d in deals
        ],
        'places': [
            {'id': p.id, 'title': p.name, 'subtitle': f'{p.get_category_display()} • {p.distance_km} km from CUCEK', 'category': p.category}
            for p in places
        ],
        'events': [
            {'id': e.id, 'title': e.title, 'subtitle': f'{e.venue} • {e.start_date.strftime("%d %b %Y")}', 'event_type': e.event_type}
            for e in events
        ],
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def notifications_list(request):
    qs = Notification.objects.filter(user=request.user)[:50]
    unread_count = Notification.objects.filter(user=request.user, is_read=False).count()
    return Response({'unread_count': unread_count, 'results': NotificationSerializer(qs, many=True).data})


@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def notification_mark_read(request, pk=None):
    if pk is None:
        Notification.objects.filter(user=request.user, is_read=False).update(is_read=True, read_at=timezone.now())
        return Response({'message': 'All notifications marked as read.'})
    notif = get_object_or_404(Notification, pk=pk, user=request.user)
    notif.is_read = True
    notif.read_at = timezone.now()
    notif.save(update_fields=['is_read', 'read_at'])
    return Response(NotificationSerializer(notif).data)


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def forum_list_create(request):
    """Topic-based student forum posts (FR-36)."""
    if request.method == 'GET':
        topic = request.query_params.get('topic')
        qs = ForumPost.objects.filter(is_active=True)
        if topic:
            qs = qs.filter(topic=topic)
        return Response(ForumPostSerializer(qs, many=True).data)

    serializer = ForumPostSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    post = serializer.save(author=request.user)
    return Response(ForumPostSerializer(post).data, status=status.HTTP_201_CREATED)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def forum_comment_create(request, post_id):
    post = get_object_or_404(ForumPost, pk=post_id, is_active=True)
    serializer = ForumCommentSerializer(data=request.data)
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    comment = serializer.save(post=post, author=request.user)
    if post.author != request.user:
        notify_user(post.author, 'community', 'New Forum Reply', f'{request.user.username} commented on "{post.title}".')
    return Response(ForumCommentSerializer(comment).data, status=status.HTTP_201_CREATED)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def forum_upvote(request, post_id):
    post = get_object_or_404(ForumPost, pk=post_id, is_active=True)
    post.upvotes += 1
    post.save(update_fields=['upvotes'])
    return Response({'upvotes': post.upvotes})


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def direct_messages_view(request):
    """Student/partner direct messaging with block enforcement (FR-37)."""
    if request.method == 'GET':
        blocked_ids = set(UserBlock.objects.filter(blocker=request.user).values_list('blocked_id', flat=True))
        qs = DirectMessage.objects.filter(
            Q(sender=request.user) | Q(recipient=request.user)
        ).exclude(sender_id__in=blocked_ids)[:80]
        return Response(DirectMessageSerializer(qs, many=True).data)

    recipient_id = request.data.get('recipient')
    body = (request.data.get('body') or '').strip()
    if not recipient_id or not body:
        return Response({'error': 'recipient and body are required.'}, status=status.HTTP_400_BAD_REQUEST)

    recipient = get_object_or_404(User, pk=recipient_id, is_active=True, is_deleted=False)
    if recipient == request.user:
        return Response({'error': 'Cannot send direct message to yourself.'}, status=status.HTTP_400_BAD_REQUEST)
    if UserBlock.objects.filter(blocker=recipient, blocked=request.user).exists():
        return Response({'error': 'You cannot message this user.'}, status=status.HTTP_403_FORBIDDEN)

    msg = DirectMessage.objects.create(
        sender=request.user,
        recipient=recipient,
        subject=request.data.get('subject', ''),
        body=body,
        context_type=request.data.get('context_type', ''),
        context_id=request.data.get('context_id'),
    )
    notify_user(recipient, 'community', 'New Direct Message', f'{request.user.username}: {body[:80]}')
    return Response(DirectMessageSerializer(msg).data, status=status.HTTP_201_CREATED)


@api_view(['GET', 'POST', 'DELETE'])
@permission_classes([IsAuthenticated])
def block_user_view(request):
    if request.method == 'GET':
        blocks = UserBlock.objects.filter(blocker=request.user).select_related('blocked')
        return Response([{'user_id': b.blocked_id, 'username': b.blocked.username} for b in blocks])

    target_id = request.data.get('user_id')
    if not target_id:
        return Response({'error': 'user_id is required.'}, status=status.HTTP_400_BAD_REQUEST)
    if request.method == 'POST':
        if int(target_id) == request.user.id:
            return Response({'error': 'Cannot block yourself.'}, status=status.HTTP_400_BAD_REQUEST)
        target = get_object_or_404(User, pk=target_id)
        UserBlock.objects.get_or_create(blocker=request.user, blocked=target)
        return Response({'message': f'Blocked {target.username}.'})

    UserBlock.objects.filter(blocker=request.user, blocked_id=target_id).delete()
    return Response({'message': 'User unblocked.'})


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def lost_found_list_create(request):
    """Lost & Found board with contact protection until claim acceptance (FR-68)."""
    if request.method == 'GET':
        mode = request.query_params.get('mode')
        qs = LostFoundItem.objects.all()
        if mode in ('lost', 'found'):
            qs = qs.filter(mode=mode)
        return Response(LostFoundItemSerializer(qs, many=True, context={'request': request}).data)

    serializer = LostFoundItemSerializer(data=request.data, context={'request': request})
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    item = LostFoundItem.objects.create(
        poster=request.user,
        mode=serializer.validated_data['mode'],
        title=serializer.validated_data['title'],
        description=serializer.validated_data['description'],
        location=serializer.validated_data['location'],
        item_date=serializer.validated_data['item_date'],
        contact_note=request.data.get('contact_note', 'In-app message after claim approval'),
    )
    return Response(LostFoundItemSerializer(item, context={'request': request}).data, status=status.HTTP_201_CREATED)


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def lost_found_claim(request, item_id):
    item = get_object_or_404(LostFoundItem, pk=item_id)
    if request.method == 'GET':
        if item.poster != request.user:
            claims = item.claims.filter(claimant=request.user)
        else:
            claims = item.claims.all()
        return Response(LostFoundClaimSerializer(claims, many=True).data)

    if item.poster == request.user:
        return Response({'error': 'You cannot claim your own post.'}, status=status.HTTP_400_BAD_REQUEST)
    detail = (request.data.get('verification_detail') or '').strip()
    if not detail:
        return Response({'error': 'Please describe identifying details to verify ownership.'}, status=status.HTTP_400_BAD_REQUEST)

    claim, created = LostFoundClaim.objects.get_or_create(
        item=item, claimant=request.user, defaults={'verification_detail': detail}
    )
    if not created:
        claim.verification_detail = detail
        claim.save(update_fields=['verification_detail'])
    notify_user(item.poster, 'community', 'New Lost & Found Claim', f'{request.user.username} submitted a claim on "{item.title}".')
    return Response(LostFoundClaimSerializer(claim).data, status=status.HTTP_201_CREATED)


@api_view(['PATCH'])
@permission_classes([IsAuthenticated])
def lost_found_claim_decide(request, claim_id):
    claim = get_object_or_404(LostFoundClaim, pk=claim_id)
    if claim.item.poster != request.user:
        return Response({'error': 'Only the item poster can accept or reject claims.'}, status=status.HTTP_403_FORBIDDEN)
    decision = request.data.get('status')
    if decision not in ('accepted', 'rejected'):
        return Response({'error': 'status must be accepted or rejected.'}, status=status.HTTP_400_BAD_REQUEST)
    claim.status = decision
    claim.save(update_fields=['status'])
    if decision == 'accepted':
        claim.item.status = 'claimed'
        claim.item.save(update_fields=['status'])
        notify_user(
            claim.claimant,
            'community',
            'Lost & Found Claim Accepted',
            f'Contact details unlocked for "{claim.item.title}": {claim.item.contact_note}',
        )
    return Response(LostFoundClaimSerializer(claim).data)


@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def shared_rides_list_create(request):
    """Student ride sharing without platform fare handling (FR-70)."""
    if request.method == 'GET':
        blocked_ids = set(UserBlock.objects.filter(blocker=request.user).values_list('blocked_id', flat=True))
        rides = SharedRide.objects.filter(is_active=True, departure_time__gte=timezone.now()).exclude(
            poster_id__in=blocked_ids
        )
        return Response(SharedRideSerializer(rides, many=True, context={'request': request}).data)

    serializer = SharedRideSerializer(data=request.data, context={'request': request})
    if not serializer.is_valid():
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    ride = serializer.save(poster=request.user)
    return Response(SharedRideSerializer(ride, context={'request': request}).data, status=status.HTTP_201_CREATED)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def shared_ride_join(request, ride_id):
    ride = get_object_or_404(SharedRide, pk=ride_id, is_active=True)
    if ride.poster == request.user:
        return Response({'error': 'You are the host of this ride.'}, status=status.HTTP_400_BAD_REQUEST)
    if UserBlock.objects.filter(blocker=ride.poster, blocked=request.user).exists():
        return Response({'error': 'Cannot join this ride.'}, status=status.HTTP_403_FORBIDDEN)
    if ride.participants.filter(student=request.user).exists():
        return Response({'error': 'Already joined this ride.'}, status=status.HTTP_400_BAD_REQUEST)
    if ride.participants.count() >= ride.seats_total:
        return Response({'error': 'No seats left in this ride.'}, status=status.HTTP_400_BAD_REQUEST)

    RideParticipant.objects.create(ride=ride, student=request.user, note=request.data.get('note', ''))
    notify_user(ride.poster, 'community', 'Ride Companion Joined', f'{request.user.username} joined your ride to {ride.destination}.')
    return Response({'message': 'Joined shared ride. Remember: Campus Connect does not handle fares.'})


@api_view(['POST'])
@permission_classes([AllowAny])
def ai_campus_assistant(request):
    """Grounded CUCEK campus assistant answering ONLY from approved platform records with citations (FR-71)."""
    question = (request.data.get('question') or '').strip()
    if not question:
        return Response({'error': 'Please enter a question.'}, status=status.HTTP_400_BAD_REQUEST)

    q_lower = question.lower()
    tokens = [w for w in re.findall(r'[a-z0-9]+', q_lower) if len(w) > 2]
    stop = {'what', 'where', 'when', 'how', 'the', 'for', 'near', 'cucek', 'campus', 'any', 'are', 'there', 'can', 'find', 'show', 'tell', 'about'}
    keywords = [t for t in tokens if t not in stop] or tokens

    citations = []
    facts = []

    def _matches(text):
        low = (text or '').lower()
        return any(k in low for k in keywords)

    # Search Hostels (max 2 to keep multi-topic answers balanced)
    if any(w in q_lower for w in ('hostel', 'pg', 'room', 'stay', 'rent', 'ladies', 'mens', 'accommodation', 'deposit')) or not keywords:
        added_h = 0
        for h in Hostel.objects.filter(is_active=True):
            blob = f'{h.name} {h.area} {h.hostel_type} {h.description} {" ".join(h.amenities)}'
            if 'hostel' in q_lower or 'stay' in q_lower or _matches(blob):
                facts.append(
                    f'Hostel "{h.name}" ({h.get_hostel_type_display()}, {h.area}) is INR {int(h.price_per_month)}/month, '
                    f'{h.distance_km} km from CUCEK, with {h.available_rooms}/{h.total_rooms} rooms available.'
                )
                citations.append({'type': 'hostel', 'id': h.id, 'label': f'Hostel #{h.id}: {h.name}'})
                added_h += 1
                if added_h >= 2:
                    break

    # Search Canteen & Food
    if any(w in q_lower for w in ('canteen', 'food', 'lunch', 'dosa', 'biryani', 'tea', 'coffee', 'menu', 'eat')):
        for c in Canteen.objects.filter(is_active=True):
            items = list(c.menu_items.filter(is_available=True)[:5])
            item_str = ', '.join(f'{m.name} (INR {int(m.price)})' for m in items)
            facts.append(f'{c.name}: available items include {item_str}.')
            citations.append({'type': 'canteen', 'id': c.id, 'label': f'Canteen #{c.id}: {c.name}'})

    # Search Transit / Ferry / Bus
    if any(w in q_lower for w in ('bus', 'ferry', 'boat', 'jetty', 'transport', 'alappuzha', 'changanassery', 'mankombu', 'timetable')):
        for stop_obj in BusStop.objects.all()[:4]:
            scheds = list(stop_obj.schedules.filter(is_active=True)[:2])
            sched_str = '; '.join(f'Route {s.route_number} to {s.destination} ({", ".join(s.arrival_times[:3])})' for s in scheds)
            facts.append(f'{stop_obj.name} ({stop_obj.mode}, static timetable — not live GPS): {sched_str}.')
            citations.append({'type': 'transit', 'id': stop_obj.id, 'label': f'Transit #{stop_obj.id}: {stop_obj.name}'})

    # Search Events & Notices
    if any(w in q_lower for w in ('event', 'fest', 'hackathon', 'workshop', 'notice', 'circular', 'exam', 'club')):
        for ev in Event.objects.filter(is_active=True, status='published')[:3]:
            facts.append(f'Event "{ev.title}" at {ev.venue} on {ev.start_date.strftime("%d %b %Y %H:%M")} ({ev.organizer_label}).')
            citations.append({'type': 'event', 'id': ev.id, 'label': f'Event #{ev.id}: {ev.title}'})
        for n in Notice.objects.filter(is_active=True)[:2]:
            facts.append(f'Notice "{n.title}" ({n.source}): {n.content[:120]}')
            citations.append({'type': 'notice', 'id': n.id, 'label': f'Notice #{n.id}: {n.title}'})

    # Search Places, Facilities & Marketplace
    for p in Business.objects.filter(is_active=True):
        if _matches(f'{p.name} {p.category} {p.description} {p.address}'):
            facts.append(f'Place "{p.name}" ({p.get_category_display()}) at {p.address}, {p.distance_km} km from CUCEK.')
            citations.append({'type': 'place', 'id': p.id, 'label': f'Place #{p.id}: {p.name}'})
            if len(facts) >= 6:
                break

    for fac in CampusFacility.objects.all():
        if _matches(f'{fac.name} {fac.facility_type} {fac.building} {fac.description}'):
            facts.append(f'Campus facility "{fac.name}" ({fac.building}, {fac.floor}) — Hours: {fac.hours}.')
            citations.append({'type': 'facility', 'id': fac.id, 'label': f'Facility #{fac.id}: {fac.name}'})

    for deal in MarketplaceItem.objects.filter(status='available'):
        if _matches(f'{deal.title} {deal.category} {deal.description}'):
            facts.append(f'Campus Deal "{deal.title}" ({deal.get_listing_type_display()}) for INR {int(deal.price)} ({deal.condition}).')
            citations.append({'type': 'marketplace', 'id': deal.id, 'label': f'Deal #{deal.id}: {deal.title}'})
            if len(facts) >= 8:
                break

    if any(w in q_lower for w in ('policy', 'prohibited', 'deposit', 'refund', 'cancel')):
        cfg = PlatformSetting.get_solo()
        facts.append(f'Booking hold deposit is INR {int(cfg.booking_deposit_amount)}. {cfg.cancellation_policy}')
        facts.append(f'Prohibited items policy: {cfg.prohibited_items_policy}')
        citations.append({'type': 'policy', 'id': 1, 'label': 'Platform Policy & Deposit Rules'})

    if not facts:
        return Response({
            'grounded': False,
            'answer': (
                'I do not have verified platform data matching that question yet. '
                'Try asking about CUCEK hostels, Pulincunnu buses/ferry schedules, campus canteen menu, '
                'nearby places, Campus Deals, events, or policies.'
            ),
            'citations': [],
        })

    answer = 'Based on verified CUCEK Campus Connect records:\n• ' + '\n• '.join(facts[:6])
    return Response({
        'grounded': True,
        'answer': answer,
        'citations': citations[:6],
    })
