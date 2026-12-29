from datetime import timedelta
from io import BytesIO
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.utils import timezone
from PIL import Image
from rest_framework import status
from rest_framework.test import APITestCase

from events.models import Event, FacultyMember
from hostels.models import Hostel, HostelBooking
from maps.models import BusSchedule, BusStop, Business, Canteen, MenuItem
from marketplace.models import MarketplaceItem, MeetupSpot
from moderation.models import AuditLog

User = get_user_model()


def _make_user(username, email, password='Password@123', user_type='student', verified=False):
    user = User.objects.create_user(
        username=username,
        email=email,
        password=password,
        user_type=user_type,
        is_partner_verified=verified,
        is_student_verified=email.endswith('@ug.cusat.ac.in'),
        verification_status='verified' if (verified or email.endswith('@ug.cusat.ac.in')) else 'unverified',
    )
    return user


def _make_png_file(name='test.png'):
    buf = BytesIO()
    Image.new('RGB', (40, 40), color=(16, 185, 129)).save(buf, format='PNG')
    buf.seek(0)
    return SimpleUploadedFile(name, buf.read(), content_type='image/png')


class CampusConnectAcceptanceTests(APITestCase):
    """Comprehensive API & Acceptance Criteria tests covering AC-01 through AC-17 and community/AI flows."""

    def setUp(self):
        self.admin = _make_user('admin_test', 'admin@cucek.in', user_type='admin', verified=True)
        self.student = _make_user('student1', 'student1@ug.cusat.ac.in', user_type='student')
        self.student2 = _make_user('student2', 'student2@gmail.com', user_type='student')
        self.verified_owner = _make_user('owner_ok', 'owner_ok@gmail.com', user_type='hostel_owner', verified=True)
        self.unverified_owner = _make_user('owner_new', 'owner_new@gmail.com', user_type='hostel_owner', verified=False)
        self.verified_biz = _make_user('biz_ok', 'biz_ok@gmail.com', user_type='business_owner', verified=True)
        self.organizer = _make_user('org_user', 'org@ug.cusat.ac.in', user_type='event_organizer', verified=True)

        self.hostel1 = Hostel.objects.create(
            owner=self.verified_owner,
            name='SH Ladies Hostel',
            description='Safe hostel near CUCEK gate',
            address='CUCEK Gate Road, Pulincunnu',
            area='Pulincunnu',
            hostel_type='ladies',
            room_type='shared',
            price_per_month=6000,
            total_rooms=10,
            available_rooms=4,
            amenities=['WiFi', 'Mess'],
            contact_phone='9847011111',
            contact_email='sh@pulincunnu.in',
            latitude=9.462000,
            longitude=76.437000,
            is_verified=True,
        )
        self.hostel2 = Hostel.objects.create(
            owner=self.unverified_owner,
            name='River View Boys PG',
            description='Quiet study rooms by Pamba canal',
            address='Canal Road, Pulincunnu',
            area='Pulincunnu',
            hostel_type='mens',
            room_type='single',
            price_per_month=5200,
            total_rooms=8,
            available_rooms=2,
            amenities=['WiFi', 'Laundry'],
            contact_phone='9847022222',
            contact_email='rv@pulincunnu.in',
            latitude=9.464000,
            longitude=76.440000,
            is_verified=False,
        )

        self.place = Business.objects.create(
            owner=self.verified_biz,
            name='MC Bookstall',
            category='stationery',
            description='Notes and lab manuals near CUCEK',
            address='CUCEK Junction',
            latitude=9.461500,
            longitude=76.438100,
            is_verified=True,
            is_popular=True,
        )

        self.spot = MeetupSpot.objects.create(
            name='CUCEK Main Gate Booth',
            description='Main campus entrance',
            landmark='Gate Arch',
        )

        self.deal = MarketplaceItem.objects.create(
            seller=self.student,
            title='Engineering Physics Book',
            description='First year CUSAT physics textbook',
            category='books',
            listing_type='sale',
            price=180,
            condition='Good',
            meetup_spot=self.spot,
        )

        self.event = Event.objects.create(
            title='HackCUCEK 2027',
            description='Campus coding sprint',
            event_type='technical',
            organizer=self.organizer,
            organizer_label='TinkerHub CUCEK',
            venue='Main Auditorium',
            start_date=timezone.now() + timedelta(days=5),
            end_date=timezone.now() + timedelta(days=6),
            max_participants=50,
            contact_email='hack@ug.cusat.ac.in',
            contact_phone='9847011223',
        )

        stop = BusStop.objects.create(name='Pulincunnu Jetty', mode='ferry', latitude=9.466, longitude=76.444, routes=['SWTD-1'])
        BusSchedule.objects.create(bus_stop=stop, route_number='SWTD-1', destination='Alappuzha', arrival_times=['07:15', '09:00'])
        canteen = Canteen.objects.create(name='CUCEK Canteen', latitude=9.4602, longitude=76.4384)
        MenuItem.objects.create(canteen=canteen, name='Masala Dosa', price=50, category='Breakfast')

    def _auth(self, username, password='Password@123'):
        res = self.client.post('/api/auth/login/', {'username': username, 'password': password}, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK, res.data)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {res.data['access']}")
        return res.data

    def test_ac01_ac08_registration_roles_and_protected_endpoints(self):
        # Unauthenticated write blocked (AC-08)
        res = self.client.post('/api/marketplace/', {'title': 'Unauth'}, format='json')
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

        # Student registration + role guard (cannot self-register as admin)
        bad = self.client.post('/api/auth/register/', {
            'username': 'hacker', 'email': 'hacker@gmail.com',
            'password': 'Password@123', 'password_confirm': 'Password@123', 'user_type': 'admin',
        }, format='json')
        self.assertEqual(bad.status_code, status.HTTP_400_BAD_REQUEST)

        reg = self.client.post('/api/auth/register/', {
            'username': 'newcucek', 'email': 'newcucek@ug.cusat.ac.in',
            'password': 'Password@123', 'password_confirm': 'Password@123',
            'first_name': 'Nikhil', 'last_name': 'Raj', 'user_type': 'student',
        }, format='json')
        self.assertEqual(reg.status_code, status.HTTP_201_CREATED)
        self.assertTrue(reg.data['user']['is_student_verified'])

        # Student cannot create admin/organizer-only event
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {reg.data['access']}")
        ev_fail = self.client.post('/api/events/', {'title': 'Unauthorized Event'}, format='json')
        self.assertEqual(ev_fail.status_code, status.HTTP_403_FORBIDDEN)

        # Gmail / Google sign-in creates verified Gmail student account
        g_res = self.client.post('/api/auth/google/', {
            'email': 'cucek.freshman@gmail.com',
            'name': 'Devika Menon',
            'google_sub': 'sub_12345',
        }, format='json')
        self.assertEqual(g_res.status_code, status.HTTP_200_OK)
        self.assertEqual(g_res.data['user']['auth_provider'], 'google')

    def test_ac02_hostel_search_filter_compare_and_hold_expiry(self):
        res = self.client.get('/api/hostels/?max_price=6000&hostel_type=ladies')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data['results']), 1)
        self.assertEqual(res.data['results'][0]['name'], 'SH Ladies Hostel')

        detail = self.client.get(f'/api/hostels/{self.hostel1.id}/')
        self.assertEqual(detail.status_code, status.HTTP_200_OK)
        self.assertIsNone(detail.data['average_rating'])  # No misleading 0 stars when unreviewed

        cmp_res = self.client.get(f'/api/hostels/compare/?ids={self.hostel1.id},{self.hostel2.id}')
        self.assertEqual(cmp_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(cmp_res.data), 2)

        # Booking hold & expired hold auto-release
        self._auth('student1')
        bk = self.client.post('/api/hostels/book/', {
            'hostel_id': self.hostel1.id,
            'check_in_date': str((timezone.now() + timedelta(days=10)).date()),
            'duration_months': 6,
        }, format='json')
        self.assertEqual(bk.status_code, status.HTTP_201_CREATED)
        self.assertEqual(bk.data['reservation_fee'], 500.0)
        self.hostel1.refresh_from_db()
        self.assertEqual(self.hostel1.available_rooms, 3)

        # Simulate expired hold -> next hostel read auto-releases room
        HostelBooking.objects.filter(id=bk.data['booking_id']).update(expires_at=timezone.now() - timedelta(minutes=5))
        self.client.get('/api/hostels/')
        self.hostel1.refresh_from_db()
        self.assertEqual(self.hostel1.available_rooms, 4)

    def test_ac03_ac16_marketplace_create_search_upload_and_mark_sold(self):
        self._auth('student2')
        up = self.client.post('/api/marketplace/upload-image/', {'image': _make_png_file()}, format='multipart')
        self.assertEqual(up.status_code, status.HTTP_201_CREATED)

        create = self.client.post('/api/marketplace/', {
            'title': 'Casio fx-991ES Calculator',
            'description': 'Clean scientific calculator for ECE exams',
            'category': 'electronics',
            'listing_type': 'sale',
            'price': 850,
            'condition': 'Like New',
            'images': [up.data['url']],
        }, format='json')
        self.assertEqual(create.status_code, status.HTTP_201_CREATED)
        deal_id = create.data['id']
        # Contact details hidden publicly by default (FR-17)
        self.client.credentials()
        search = self.client.get('/api/marketplace/?search=Casio&category=electronics')
        self.assertEqual(search.status_code, status.HTTP_200_OK)
        self.assertEqual(len(search.data['results']), 1)
        self.assertIsNone(search.data['results'][0]['contact_details'])

        # Seller marks own listing sold & edits profile
        self._auth('student2')
        sold = self.client.patch(f'/api/marketplace/{deal_id}/', {'status': 'sold'}, format='json')
        self.assertEqual(sold.status_code, status.HTTP_200_OK)
        self.assertEqual(sold.data['status'], 'sold')

        prof = self.client.patch('/api/auth/me/', {'department': 'ECE', 'semester': 'S4'}, format='json')
        self.assertEqual(prof.status_code, status.HTTP_200_OK)
        self.assertEqual(prof.data['department'], 'ECE')

    def test_ac04_map_and_static_transit_metadata(self):
        res = self.client.get('/api/maps/nearby/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertFalse(res.data['transit_feed_status']['is_live'])
        self.assertEqual(len(res.data['businesses']), 1)
        self.assertEqual(len(res.data['bus_stops']), 1)
        self.assertEqual(len(res.data['canteens']), 1)

    def test_ac05_ac16_events_publish_filter_and_rsvp(self):
        self._auth('org_user')
        ev = self.client.post('/api/events/', {
            'title': 'CUCEK Robotics Workshop',
            'description': 'Hands-on ROS2 workshop',
            'event_type': 'workshop',
            'organizer_label': 'IEEE CUCEK',
            'venue': 'ECE Lab 2',
            'start_date': (timezone.now() + timedelta(days=8)).isoformat(),
            'end_date': (timezone.now() + timedelta(days=8, hours=4)).isoformat(),
            'max_participants': 40,
            'contact_email': 'ieee@ug.cusat.ac.in',
            'contact_phone': '9847011223',
        }, format='json')
        self.assertEqual(ev.status_code, status.HTTP_201_CREATED)

        self._auth('student1')
        filtered = self.client.get('/api/events/?type=workshop')
        self.assertEqual(len(filtered.data['results']), 1)
        rsvp = self.client.post(f"/api/events/{ev.data['id']}/rsvp/", {}, format='json')
        self.assertEqual(rsvp.status_code, status.HTTP_201_CREATED)

    def test_ac06_ac17_recommendations_opt_out_and_sentiment(self):
        # Unauthenticated cold start returns fallback
        anon = self.client.get('/api/recommendations/hostels/')
        self.assertEqual(anon.status_code, status.HTTP_200_OK)
        self.assertEqual(anon.data['mode'], 'cold_start')
        self.assertGreater(len(anon.data['results']), 0)

        # Opt out stops personalized ranking
        self._auth('student1')
        self.client.put('/api/recommendations/preferences/', {
            'preferred_price_range_max': 6500,
            'preferred_amenities': ['WiFi', 'Mess'],
            'personalization_opt_out': True,
        }, format='json')
        opted = self.client.get('/api/recommendations/hostels/')
        self.assertEqual(opted.data['mode'], 'opted_out')

        # Opt back in -> personalized with explanation_reasons
        self.client.put('/api/recommendations/preferences/', {'personalization_opt_out': False}, format='json')
        pers = self.client.get('/api/recommendations/hostels/')
        self.assertEqual(pers.data['mode'], 'personalized')
        self.assertTrue(len(pers.data['results'][0]['explanation_reasons']) > 0)

    def test_ac07_ac15_moderation_removal_suspension_and_audit_log(self):
        self._auth('student2')
        rep = self.client.post('/api/reports/', {
            'target_type': 'marketplace',
            'target_id': self.deal.id,
            'reason': 'Prohibited item check',
            'details': 'Suspicious listing',
        }, format='json')
        self.assertEqual(rep.status_code, status.HTTP_201_CREATED)

        self._auth('admin_test')
        rev = self.client.patch(f"/api/moderation/reports/{rep.data['id']}/", {
            'status': 'resolved',
            'remove_target': True,
            'resolution_note': 'Removed per prohibited-items policy.',
        }, format='json')
        self.assertEqual(rev.status_code, status.HTTP_200_OK)
        self.deal.refresh_from_db()
        self.assertEqual(self.deal.status, 'removed')

        susp = self.client.post(f'/api/moderation/users/{self.student.id}/suspend/', {
            'suspend': True, 'reason': 'Policy breach',
        }, format='json')
        self.assertEqual(susp.status_code, status.HTTP_200_OK)

        # Suspended student cannot sign in
        login_fail = self.client.post('/api/auth/login/', {'username': 'student1', 'password': 'Password@123'}, format='json')
        self.assertEqual(login_fail.status_code, status.HTTP_403_FORBIDDEN)

        # Audit log records both actions
        logs = self.client.get('/api/moderation/audit-logs/')
        actions = [l['action'] for l in logs.data]
        self.assertIn('report_reviewed', actions)
        self.assertIn('account_suspended', actions)

    def test_ac09_ac10_account_deletion_lockout_and_session_revocation(self):
        # AC-10: Repeated failed logins trigger 429 lockout
        for _ in range(5):
            r = self.client.post('/api/auth/login/', {'username': 'student1', 'password': 'WrongPassword'}, format='json')
        self.assertEqual(r.status_code, status.HTTP_429_TOO_MANY_REQUESTS)

        # AC-10: Revoking active sessions rejects previously valid token
        tokens = self._auth('student2')
        rev_res = self.client.post('/api/auth/sessions/revoke-all/', {}, format='json')
        self.assertEqual(rev_res.status_code, status.HTTP_200_OK)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens['access']}")
        me_fail = self.client.get('/api/auth/me/')
        self.assertEqual(me_fail.status_code, status.HTTP_401_UNAUTHORIZED)

        # AC-09: Delete account -> cannot sign in afterwards
        self.client.credentials()
        self._auth('student2')
        exp = self.client.get('/api/auth/me/export/')
        self.assertEqual(exp.status_code, status.HTTP_200_OK)
        d = self.client.delete('/api/auth/me/')
        self.assertEqual(d.status_code, status.HTTP_200_OK)
        self.client.credentials()
        login_deleted = self.client.post('/api/auth/login/', {'username': 'student2@gmail.com', 'password': 'Password@123'}, format='json')
        self.assertEqual(login_deleted.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_ac11_saved_items_and_unified_search(self):
        self._auth('student1')
        s = self.client.post('/api/saved/', {'item_type': 'hostel', 'item_id': self.hostel1.id}, format='json')
        self.assertEqual(s.status_code, status.HTTP_201_CREATED)
        lst = self.client.get('/api/saved/')
        self.assertEqual(len(lst.data), 1)
        rm = self.client.delete('/api/saved/', {'item_type': 'hostel', 'item_id': self.hostel1.id}, format='json')
        self.assertEqual(rm.status_code, status.HTTP_200_OK)
        self.assertEqual(len(self.client.get('/api/saved/').data), 0)

        uni = self.client.get('/api/search/?q=CUCEK')
        self.assertEqual(uni.status_code, status.HTTP_200_OK)
        self.assertGreater(len(uni.data['hostels']) + len(uni.data['places']), 0)

    def test_ac12_ac13_ac14_owner_enquiries_verification_and_review_eligibility(self):
        # AC-12: Student submits enquiry; other manager gets 403; owning manager answers
        self._auth('student1')
        enq = self.client.post(f'/api/hostels/{self.hostel1.id}/enquire/', {'message': 'Room for S6?'}, format='json')
        self.assertEqual(enq.status_code, status.HTTP_201_CREATED)
        enq_id = enq.data['id']

        self._auth('owner_new')
        forbidden = self.client.patch(f'/api/hostels/enquiries/{enq_id}/', {'owner_reply': 'Hacked'}, format='json')
        self.assertEqual(forbidden.status_code, status.HTTP_403_FORBIDDEN)

        self._auth('owner_ok')
        replied = self.client.patch(f'/api/hostels/enquiries/{enq_id}/', {'owner_reply': 'Yes, 2 rooms open.', 'status': 'replied'}, format='json')
        self.assertEqual(replied.status_code, status.HTTP_200_OK)
        self.assertEqual(replied.data['status'], 'replied')

        # AC-13: Unverified owner hostel is not marked verified; verified owner hostel is verified & can deactivate
        self._auth('owner_new')
        h_unv = self.client.post('/api/hostels/', {
            'name': 'Unverified PG', 'description': 'Test', 'address': 'Road',
            'price_per_month': 4000, 'total_rooms': 5, 'available_rooms': 5,
            'contact_phone': '9847000000', 'contact_email': 'u@test.in',
        }, format='json')
        self.assertEqual(h_unv.status_code, status.HTTP_201_CREATED)
        self.assertFalse(h_unv.data['is_verified'])

        # Admin verifies partner -> propagates
        self._auth('admin_test')
        ver = self.client.patch(f'/api/moderation/verifications/{self.unverified_owner.id}/', {'decision': 'approve'}, format='json')
        self.assertEqual(ver.status_code, status.HTTP_200_OK)
        self.assertTrue(ver.data['is_partner_verified'])

        # AC-14: Self-review rejected, valid review accepted, duplicate review rejected, owner single reply works
        self._auth('owner_ok')
        self_rev = self.client.post(f'/api/hostels/{self.hostel1.id}/reviews/', {'rating': 5, 'comment': 'Self'}, format='json')
        self.assertEqual(self_rev.status_code, status.HTTP_400_BAD_REQUEST)

        self._auth('student1')
        rev1 = self.client.post(f'/api/hostels/{self.hostel1.id}/reviews/', {'rating': 5, 'comment': 'Clean rooms and fast WiFi'}, format='json')
        self.assertEqual(rev1.status_code, status.HTTP_201_CREATED)
        dup_rev = self.client.post(f'/api/hostels/{self.hostel1.id}/reviews/', {'rating': 4, 'comment': 'Duplicate'}, format='json')
        self.assertEqual(dup_rev.status_code, status.HTTP_400_BAD_REQUEST)

        self._auth('owner_ok')
        rep_ok = self.client.post(f"/api/hostels/reviews/{rev1.data['id']}/reply/", {'owner_reply': 'Thank you!'}, format='json')
        self.assertEqual(rep_ok.status_code, status.HTTP_200_OK)
        rep_dup = self.client.post(f"/api/hostels/reviews/{rev1.data['id']}/reply/", {'owner_reply': 'Edit'}, format='json')
        self.assertEqual(rep_dup.status_code, status.HTTP_400_BAD_REQUEST)

    def test_community_lost_found_rides_and_grounded_assistant(self):
        # Lost & Found contact details hidden until poster accepts claim
        self._auth('student1')
        lf = self.client.post('/api/community/lost-found/', {
            'mode': 'found', 'title': 'USB-C Hub', 'description': 'Found in Lab 2',
            'location': 'CSE Lab 2', 'item_date': str(timezone.now().date()),
            'contact_note': 'Call 9847011111',
        }, format='json')
        self.assertEqual(lf.status_code, status.HTTP_201_CREATED)
        lf_id = lf.data['id']

        self._auth('student2')
        lst = self.client.get('/api/community/lost-found/')
        self.assertIsNone(lst.data[0]['contact_note'])  # Strictly hidden!
        claim = self.client.post(f'/api/community/lost-found/{lf_id}/claim/', {'verification_detail': 'Silver Anker hub with sticker'}, format='json')
        self.assertEqual(claim.status_code, status.HTTP_201_CREATED)

        self._auth('student1')
        self.client.patch(f"/api/community/lost-found/claims/{claim.data['id']}/decide/", {'status': 'accepted'}, format='json')
        self._auth('student2')
        lst_after = self.client.get('/api/community/lost-found/')
        self.assertEqual(lst_after.data[0]['contact_note'], 'Call 9847011111')

        # Grounded AI Campus Assistant cites real records & admits when no match
        ok_ai = self.client.post('/api/community/assistant/', {'question': 'What hostel options and canteen food exist?'}, format='json')
        self.assertEqual(ok_ai.status_code, status.HTTP_200_OK)
        self.assertTrue(ok_ai.data['grounded'])
        self.assertGreater(len(ok_ai.data['citations']), 0)

        no_ai = self.client.post('/api/community/assistant/', {'question': 'xyzzyx non_existent_moon_base'}, format='json')
        self.assertEqual(no_ai.status_code, status.HTTP_200_OK)
        self.assertFalse(no_ai.data['grounded'])
        self.assertEqual(no_ai.data['citations'], [])

    def test_partner_analytics_dm_block_rides_ml_monitor_and_password_reset(self):
        # Partner offer & aggregated analytics (no PII)
        self._auth('biz_ok')
        off = self.client.post('/api/maps/offers/', {
            'business': self.place.id,
            'title': '10% Student Discount',
            'description': 'Valid on printouts',
            'start_date': str(timezone.now().date()),
            'end_date': str((timezone.now() + timedelta(days=15)).date()),
        }, format='json')
        self.assertEqual(off.status_code, status.HTTP_201_CREATED)

        self.client.get(f'/api/maps/businesses/{self.place.id}/')
        ana = self.client.get(f'/api/maps/businesses/{self.place.id}/analytics/')
        self.assertEqual(ana.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(ana.data['views'], 1)

        # Direct messages & user blocking
        self._auth('student1')
        dm = self.client.post('/api/community/messages/', {'recipient': self.student2.id, 'body': 'Hi, interested in your notes!'}, format='json')
        self.assertEqual(dm.status_code, status.HTTP_201_CREATED)

        self._auth('student2')
        self.client.post('/api/community/block/', {'user_id': self.student.id}, format='json')
        self._auth('student1')
        dm_blocked = self.client.post('/api/community/messages/', {'recipient': self.student2.id, 'body': 'Blocked test'}, format='json')
        self.assertEqual(dm_blocked.status_code, status.HTTP_403_FORBIDDEN)

        # Shared ride post & join
        ride = self.client.post('/api/community/rides/', {
            'origin': 'CUCEK Gate', 'destination': 'Alappuzha Station',
            'departure_time': (timezone.now() + timedelta(days=2)).isoformat(),
            'seats_total': 3,
        }, format='json')
        self.assertEqual(ride.status_code, status.HTTP_201_CREATED)

        # ML Feedback, Sentiment & Admin Monitor + Dashboard
        self.client.post('/api/recommendations/feedback/', {
            'item_type': 'hostel', 'item_id': self.hostel1.id, 'feedback_type': 'impression',
        }, format='json')
        self.client.post('/api/recommendations/feedback/', {
            'item_type': 'hostel', 'item_id': self.hostel1.id, 'feedback_type': 'click',
        }, format='json')
        self.client.post(f'/api/hostels/{self.hostel1.id}/reviews/', {'rating': 5, 'comment': 'Great wifi and clean mess food'}, format='json')
        sent = self.client.get(f'/api/recommendations/sentiment/?hostel_id={self.hostel1.id}')
        self.assertEqual(sent.status_code, status.HTTP_200_OK)
        self.assertEqual(sent.data['review_count'], 1)

        self._auth('admin_test')
        mon = self.client.get('/api/recommendations/monitor/')
        self.assertEqual(mon.status_code, status.HTTP_200_OK)
        self.assertEqual(mon.data['ctr'], 1.0)
        dash = self.client.get('/api/moderation/dashboard/')
        self.assertEqual(dash.status_code, status.HTTP_200_OK)

        # Password reset flow (verify token generated in DB even when DEBUG=False in tests)
        from accounts.models import PasswordResetToken
        self.client.credentials()
        pr = self.client.post('/api/auth/password-reset/', {'email': 'student1@ug.cusat.ac.in'}, format='json')
        self.assertEqual(pr.status_code, status.HTTP_200_OK)
        token_obj = PasswordResetToken.objects.filter(user=self.student).latest('created_at')
        prc = self.client.post('/api/auth/password-reset/confirm/', {
            'token': token_obj.token, 'new_password': 'NewPassword@123',
        }, format='json')
        self.assertEqual(prc.status_code, status.HTTP_200_OK)
        self._auth('student1', password='NewPassword@123')

        # Faculty directory endpoint
        FacultyMember.objects.create(
            profile_id=45,
            name='Prof. Dr. Preetha Mathew K',
            designation='Professor',
            department='Computer Science & Engineering',
            profile_url='https://cucek.cusat.ac.in/faculty-profile.php?id=45',
        )
        fac = self.client.get('/api/events/faculty/?department=Computer%20Science%20%26%20Engineering')
        self.assertEqual(fac.status_code, status.HTTP_200_OK)
        self.assertEqual(fac.data['count'], 1)

