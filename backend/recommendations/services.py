from collections import Counter
from datetime import timedelta
from django.db.models import Count
from django.utils import timezone
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from textblob import TextBlob

from campus_connect.utils import CUCEK_LAT, CUCEK_LNG, haversine_km
from community.models import SavedItem
from hostels.models import Hostel, HostelReview
from hostels.serializers import HostelSerializer
from maps.models import Business, PlaceReview
from maps.serializers import BusinessSerializer
from marketplace.models import MarketplaceItem
from marketplace.serializers import MarketplaceItemSerializer
from .models import RecommendationFeedback, UserInteraction, UserPreference

RECOMMENDATION_DISCLAIMER = (
    'Assistive ranking only based on preferences, proximity, and peer reviews. '
    'It is not a guarantee of quality, safety, availability, or suitability.'
)

REVIEW_THEMES = {
    'wifi': ('wifi', 'wi-fi', 'internet', 'network'),
    'food': ('food', 'mess', 'tiffin', 'breakfast', 'lunch', 'dinner', 'tea', 'coffee'),
    'cleanliness': ('clean', 'neat', 'hygiene', 'tidy', 'dirty'),
    'distance': ('walk', 'near', 'close', 'distance', 'bus', 'jetty', 'gate'),
    'price': ('cheap', 'affordable', 'budget', 'price', 'rent', 'worth', 'value'),
    'safety': ('safe', 'security', 'warden', 'calm', 'quiet'),
}


class RecommendationService:
    """Explainable, privacy-preserving ranking engine for CUCEK hostels, deals, and places (FR-41 to FR-48)."""

    def __init__(self, user=None):
        self.user = user if (user and getattr(user, 'is_authenticated', False)) else None
        self.opted_out = bool(self.user and getattr(self.user, 'personalization_opt_out', False))
        self.preferences = self._load_preferences() if (self.user and not self.opted_out) else None

    def _load_preferences(self):
        prefs, _ = UserPreference.objects.get_or_create(user=self.user)
        return prefs

    def _dismissed_ids(self, item_type):
        if not self.user or self.opted_out:
            return set()
        return set(
            RecommendationFeedback.objects.filter(
                user=self.user, item_type=item_type, feedback_type='dismiss'
            ).values_list('item_id', flat=True)
        )

    def _has_personalization_signal(self):
        if not self.user or self.opted_out or not self.preferences:
            return False
        p = self.preferences
        has_pref = bool(
            p.preferred_amenities
            or p.preferred_categories
            or p.preferred_place_categories
            or p.preferred_room_type
            or float(p.preferred_price_range_max) != 12000.0
            or float(p.max_distance_km) != 5.0
        )
        has_hist = UserInteraction.objects.filter(user=self.user).exists() or SavedItem.objects.filter(user=self.user).exists()
        return has_pref or has_hist

    def _mode(self):
        if self.opted_out:
            return 'opted_out'
        if not self._has_personalization_signal():
            return 'cold_start'
        return 'personalized'

    def get_hostel_recommendations(self, limit=6):
        mode = self._mode()
        dismissed = self._dismissed_ids('hostel')
        hostels = [h for h in Hostel.objects.filter(is_active=True) if h.id not in dismissed]

        if mode != 'personalized':
            hostels.sort(
                key=lambda h: (
                    1 if h.available_rooms > 0 else 0,
                    h.average_rating or 0,
                    -float(h.distance_km),
                ),
                reverse=True,
            )
            results = []
            for h in hostels[:limit]:
                reasons = ['Non-personalized popular listing near CUCEK']
                if h.is_verified:
                    reasons.append('Admin-verified hostel profile')
                if h.average_rating:
                    reasons.append(f'Peer rated {h.average_rating}★ ({h.review_count} reviews)')
                if h.available_rooms > 0:
                    reasons.append(f'{h.available_rooms} rooms currently available')
                data = HostelSerializer(h).data
                data['recommendation_score'] = round((h.average_rating or 3.0) * 15, 1)
                data['explanation_reasons'] = reasons
                results.append(data)
            return {'mode': mode, 'disclaimer': RECOMMENDATION_DISCLAIMER, 'results': results}

        prefs = self.preferences
        scored = []
        for h in hostels:
            score = 0.0
            reasons = []
            price = float(h.price_per_month)
            pmin = float(prefs.preferred_price_range_min or 0)
            pmax = float(prefs.preferred_price_range_max or 12000)

            if pmin <= price <= pmax:
                score += 30
                reasons.append(f'Within your ₹{int(pmax):,} budget')
            elif price < pmin:
                score += 20
            else:
                score -= min(20, (price - pmax) / 500)

            dist = float(h.distance_km)
            max_d = float(prefs.max_distance_km or 5.0)
            if dist <= max_d:
                score += max(5, (max_d - dist) * 6)
                reasons.append(f'Close to CUCEK ({dist} km)')

            user_am = {a.lower() for a in (prefs.preferred_amenities or [])}
            hostel_am = {a.lower() for a in (h.amenities or [])}
            overlap = user_am.intersection(hostel_am)
            if overlap:
                score += len(overlap) * 10
                reasons.append(f'Matches amenities: {", ".join(sorted(overlap)).title()}')

            if prefs.preferred_room_type and h.room_type in (prefs.preferred_room_type, 'mixed'):
                score += 12
                reasons.append(f'Supports {h.get_room_type_display()}')

            if h.available_rooms > 0:
                score += 15
                reasons.append(f'{h.available_rooms} rooms open')

            if h.average_rating:
                score += h.average_rating * 12
                reasons.append(f'Rated {h.average_rating}★ ({h.review_count} reviews)')

            if not reasons:
                reasons.append('Active accommodation near CUCEK Pulincunnu')

            scored.append((h, round(score, 2), reasons[:4]))

        scored.sort(key=lambda row: row[1], reverse=True)
        results = []
        for h, score, reasons in scored[:limit]:
            data = HostelSerializer(h).data
            data['recommendation_score'] = score
            data['explanation_reasons'] = reasons
            results.append(data)
        return {'mode': mode, 'disclaimer': RECOMMENDATION_DISCLAIMER, 'results': results}

    def get_marketplace_recommendations(self, limit=6):
        mode = self._mode()
        dismissed = self._dismissed_ids('marketplace')
        items = list(
            MarketplaceItem.objects.filter(status='available')
            .exclude(id__in=dismissed)
            .annotate(interest_count=Count('interests'))
        )

        if mode != 'personalized':
            items.sort(key=lambda x: (x.interest_count, x.created_at.timestamp()), reverse=True)
            results = []
            for item in items[:limit]:
                reasons = ['Recent student listing at CUCEK']
                if item.interest_count:
                    reasons.append(f'{item.interest_count} student enquiries')
                data = MarketplaceItemSerializer(item).data
                data['recommendation_score'] = float(10 + item.interest_count * 5)
                data['explanation_reasons'] = reasons
                results.append(data)
            return {'mode': mode, 'disclaimer': RECOMMENDATION_DISCLAIMER, 'results': results}

        viewed_ids = list(
            UserInteraction.objects.filter(user=self.user, item_type='marketplace')
            .values_list('item_id', flat=True)
        )
        saved_ids = list(
            SavedItem.objects.filter(user=self.user, item_type='marketplace')
            .values_list('item_id', flat=True)
        )
        history_ids = set(viewed_ids + saved_ids)
        history_docs = [
            f'{i.title} {i.category} {i.description}'
            for i in MarketplaceItem.objects.filter(id__in=history_ids)
        ]

        tfidf_scores = {}
        if history_docs and items:
            corpus = [' '.join(history_docs)] + [f'{i.title} {i.category} {i.description}' for i in items]
            try:
                matrix = TfidfVectorizer(stop_words='english').fit_transform(corpus)
                sims = cosine_similarity(matrix[0:1], matrix[1:]).flatten()
                for idx, item in enumerate(items):
                    tfidf_scores[item.id] = float(sims[idx])
            except ValueError:
                pass

        pref_cats = {c.lower() for c in (self.preferences.preferred_categories or [])}
        now = timezone.now()
        scored = []
        for item in items:
            if item.seller_id == self.user.id:
                continue
            score = 0.0
            reasons = []
            if item.category.lower() in pref_cats:
                score += 25
                reasons.append(f'Matches your {item.get_category_display()} interest')
            sim = tfidf_scores.get(item.id, 0.0)
            if sim > 0.05:
                score += round(sim * 50, 2)
                reasons.append('Similar to items you viewed or saved')
            age_days = max(0, (now - item.created_at).days)
            freshness = max(0, 20 - age_days)
            score += freshness
            if age_days <= 7:
                reasons.append('Freshly posted this week')
            if item.interest_count:
                score += min(15, item.interest_count * 4)
                reasons.append('Active student interest')
            if not reasons:
                reasons.append(f'Available for {item.get_listing_type_display().lower()} at CUCEK')
            scored.append((item, round(score, 2), reasons[:4]))

        scored.sort(key=lambda row: row[1], reverse=True)
        results = []
        for item, score, reasons in scored[:limit]:
            data = MarketplaceItemSerializer(item).data
            data['recommendation_score'] = score
            data['explanation_reasons'] = reasons
            results.append(data)
        return {'mode': mode, 'disclaimer': RECOMMENDATION_DISCLAIMER, 'results': results}

    def get_business_recommendations(self, user_lat=None, user_lng=None, limit=6):
        mode = self._mode()
        dismissed = self._dismissed_ids('place')
        q_lat = float(user_lat) if user_lat else CUCEK_LAT
        q_lng = float(user_lng) if user_lng else CUCEK_LNG

        places = [b for b in Business.objects.filter(is_active=True) if b.id not in dismissed]

        if mode != 'personalized':
            places.sort(
                key=lambda b: (
                    1 if b.is_popular else 0,
                    b.average_rating or 0,
                    -(haversine_km(q_lat, q_lng, b.latitude, b.longitude) or 99),
                ),
                reverse=True,
            )
            results = []
            for p in places[:limit]:
                dist = haversine_km(q_lat, q_lng, p.latitude, p.longitude)
                reasons = [f'{dist} km from CUCEK Pulincunnu']
                if p.is_popular:
                    reasons.append('Popular student hangout')
                if p.average_rating:
                    reasons.append(f'Rated {p.average_rating}★')
                data = BusinessSerializer(p).data
                data['recommendation_score'] = round((p.average_rating or 3.5) * 15, 1)
                data['explanation_reasons'] = reasons
                results.append(data)
            return {'mode': mode, 'disclaimer': RECOMMENDATION_DISCLAIMER, 'results': results}

        pref_cats = {
            c.lower()
            for c in ((self.preferences.preferred_place_categories or []) + (self.preferences.preferred_categories or []))
        }
        today = timezone.now().date()
        scored = []
        for p in places:
            score = 0.0
            reasons = []
            dist = haversine_km(q_lat, q_lng, p.latitude, p.longitude) or 5.0
            if p.category.lower() in pref_cats:
                score += 25
                reasons.append(f'Matches your {p.get_category_display()} interest')
            if dist <= 5.0:
                score += max(4, (5.0 - dist) * 5)
                reasons.append(f'{dist} km from CUCEK')
            if p.average_rating:
                score += p.average_rating * 10
                reasons.append(f'Rated {p.average_rating}★')
            if p.offers.filter(is_active=True, end_date__gte=today).exists():
                score += 12
                reasons.append('Active student offer available')
            if p.is_verified:
                score += 8
            if not reasons:
                reasons.append('Local Pulincunnu discovery spot')
            scored.append((p, round(score, 2), reasons[:4]))

        scored.sort(key=lambda row: row[1], reverse=True)
        results = []
        for p, score, reasons in scored[:limit]:
            data = BusinessSerializer(p).data
            data['recommendation_score'] = score
            data['explanation_reasons'] = reasons
            results.append(data)
        return {'mode': mode, 'disclaimer': RECOMMENDATION_DISCLAIMER, 'results': results}

    def analyze_reviews(self, reviews):
        """Return sentiment insights and theme extraction while preserving original reviews (FR-44)."""
        sentiments = []
        theme_counts = Counter()
        polarity_sum = 0.0

        for rev in reviews:
            text = rev.comment or ''
            polarity = round(float(TextBlob(text).sentiment.polarity), 3)
            polarity_sum += polarity
            label = 'positive' if polarity > 0.1 else ('negative' if polarity < -0.1 else 'neutral')

            low = text.lower()
            matched_themes = [theme for theme, kws in REVIEW_THEMES.items() if any(kw in low for kw in kws)]
            for th in matched_themes:
                theme_counts[th] += 1

            sentiments.append({
                'review_id': rev.id,
                'user_name': rev.user.username,
                'rating': rev.rating,
                'original_comment': rev.comment,
                'polarity': polarity,
                'classification': label,
                'themes': matched_themes,
                'created_at': rev.created_at,
            })

        count = len(sentiments)
        return {
            'review_count': count,
            'average_polarity': round(polarity_sum / count, 3) if count else None,
            'top_themes': [{'theme': k, 'mentions': v} for k, v in theme_counts.most_common(5)],
            'note': 'Automated sentiment is an indicative signal only; original student reviews remain authoritative.',
            'reviews': sentiments,
        }

    @staticmethod
    def monitoring_metrics():
        """Compute recommendation quality, feedback rates, freshness, and category coverage (FR-48)."""
        fb = RecommendationFeedback.objects.all()
        counts = Counter(fb.values_list('feedback_type', flat=True))
        mode_counts = Counter(fb.values_list('ranking_mode', flat=True))
        impressions = counts.get('impression', 0)
        clicks = counts.get('click', 0)
        saves = counts.get('save', 0)
        dismisses = counts.get('dismiss', 0)

        now = timezone.now()
        hostels = list(Hostel.objects.filter(is_active=True))
        places = list(Business.objects.filter(is_active=True))
        freshness_days = [
            max(0, (now - obj.last_updated).days)
            for obj in (hostels + places)
            if obj.last_updated
        ]
        avg_freshness = round(sum(freshness_days) / len(freshness_days), 2) if freshness_days else 0

        return {
            'feedback_counts': dict(counts),
            'ranking_mode_counts': dict(mode_counts),
            'ctr': round(clicks / impressions, 3) if impressions else 0.0,
            'save_rate': round(saves / impressions, 3) if impressions else 0.0,
            'dismiss_rate': round(dismisses / impressions, 3) if impressions else 0.0,
            'avg_listing_age_days': avg_freshness,
            'hostel_type_coverage': dict(Counter(h.hostel_type for h in hostels)),
            'place_category_coverage': dict(Counter(p.category for p in places)),
            'sensitive_attributes_used': False,
        }
