from datetime import timedelta
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from community.models import ForumComment, ForumPost, LostFoundItem, SharedRide
from events.models import Club, Event, FacultyMember, Notice
from hostels.models import Hostel, HostelReview
from maps.models import BusSchedule, BusStop, Business, CampusFacility, Canteen, MenuItem, Offer, PlaceReview
from marketplace.models import MarketplaceItem, MeetupSpot
from moderation.models import PlatformSetting

User = get_user_model()


class Command(BaseCommand):
    help = 'Populate CUCEK Pulincunnu Campus Connect database with realistic student data.'

    def handle(self, *args, **options):
        self.stdout.write('Seeding CUCEK Pulincunnu data...')
        PlatformSetting.get_solo()

        # Users
        admin, _ = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@cucek.campusconnect.in',
                'user_type': 'admin',
                'first_name': 'CUCEK',
                'last_name': 'Moderator',
                'is_staff': True,
                'is_superuser': True,
                'is_student_verified': True,
                'is_partner_verified': True,
                'verification_status': 'verified',
            },
        )
        if not admin.has_usable_password():
            admin.set_password('Admin@1234')
            admin.save()

        student, _ = User.objects.get_or_create(
            username='arjun_cse',
            defaults={
                'email': 'arjun.k@ug.cusat.ac.in',
                'user_type': 'student',
                'first_name': 'Arjun',
                'last_name': 'Krishnan',
                'department': 'Computer Science & Engineering',
                'semester': 'S6',
                'college_id': 'CUCEK24CS018',
                'phone': '+91 9847011223',
                'is_student_verified': True,
                'verification_status': 'verified',
            },
        )
        if not student.has_usable_password():
            student.set_password('Student@123')
            student.save()

        student2, _ = User.objects.get_or_create(
            username='meera_ece',
            defaults={
                'email': 'meera.nair@ug.cusat.ac.in',
                'user_type': 'student',
                'first_name': 'Meera',
                'last_name': 'Nair',
                'department': 'Electronics & Communication',
                'semester': 'S4',
                'college_id': 'CUCEK25EC042',
                'phone': '+91 9847099887',
                'is_student_verified': True,
                'verification_status': 'verified',
            },
        )
        if not student2.has_usable_password():
            student2.set_password('Student@123')
            student2.save()

        hostel_owner, _ = User.objects.get_or_create(
            username='sh_warden',
            defaults={
                'email': 'warden@shhostels.in',
                'user_type': 'hostel_owner',
                'first_name': 'Lakshmi',
                'last_name': 'Thomas',
                'phone': '+91 9447122334',
                'is_partner_verified': True,
                'verification_status': 'verified',
            },
        )
        if not hostel_owner.has_usable_password():
            hostel_owner.set_password('Owner@1234')
            hostel_owner.save()

        biz_owner, _ = User.objects.get_or_create(
            username='mc_books',
            defaults={
                'email': 'hello@mcbookstall.in',
                'user_type': 'business_owner',
                'first_name': 'Mathew',
                'last_name': 'Chacko',
                'phone': '+91 9447556677',
                'is_partner_verified': True,
                'verification_status': 'verified',
            },
        )
        if not biz_owner.has_usable_password():
            biz_owner.set_password('Vendor@123')
            biz_owner.save()

        organizer, _ = User.objects.get_or_create(
            username='ieee_cucek',
            defaults={
                'email': 'events@ug.cusat.ac.in',
                'user_type': 'event_organizer',
                'first_name': 'IEEE',
                'last_name': 'CUCEK',
                'is_student_verified': True,
                'is_partner_verified': True,
                'verification_status': 'verified',
            },
        )
        if not organizer.has_usable_password():
            organizer.set_password('Events@123')
            organizer.save()

        # Hostels around CUCEK Pulincunnu
        hostels_seed = [
            {
                'owner': hostel_owner,
                'name': 'SH Ladies Accommodation',
                'description': 'Calm backwater-side hostel 600m from CUCEK Main Gate with homely Kerala mess, study hall, and 24x7 warden support.',
                'address': 'Near CUCEK Main Gate Road, Pulincunnu P.O., Kuttanad',
                'area': 'CUCEK Gate Road',
                'hostel_type': 'ladies',
                'room_type': 'shared',
                'price_per_month': 6000,
                'total_rooms': 28,
                'available_rooms': 7,
                'amenities': ['WiFi', 'Home Mess', 'Study Room', '24x7 Security', 'Drinking Water'],
                'rules': ['Gate closes at 8:30 PM', 'No outside visitors inside rooms', 'Quiet hours after 10:30 PM'],
                'contact_phone': '+91 9447122334',
                'contact_email': 'warden@shhostels.in',
                'latitude': 9.462800,
                'longitude': 76.435900,
                'is_verified': True,
            },
            {
                'owner': hostel_owner,
                'name': 'Manalayil Homes Mens Hostel',
                'description': 'Spacious student rooms along Kidangara-Mankombu Road with high-speed fiber WiFi, bike parking, and evening snacks.',
                'address': 'Kidangara-Mankombu Road, Pulincunnu, Alappuzha',
                'area': 'Kidangara Road',
                'hostel_type': 'mens',
                'room_type': 'mixed',
                'price_per_month': 5500,
                'total_rooms': 32,
                'available_rooms': 5,
                'amenities': ['WiFi', 'Mess', 'Parking', 'Laundry', 'Power Backup'],
                'rules': ['Quiet hours after 11:00 PM', 'Advance 1-month notice before vacating'],
                'contact_phone': '+91 9447122335',
                'contact_email': 'manalayil@pulincunnu.in',
                'latitude': 9.457200,
                'longitude': 76.442400,
                'is_verified': True,
            },
            {
                'owner': hostel_owner,
                'name': 'Devus Home Stay & PG',
                'description': 'Popular among first-year CUCEK students. Family-run PG with home-cooked meals and quick walk to main campus.',
                'address': 'Temple Road, Pulincunnu, Kuttanad',
                'area': 'Pulincunnu Junction',
                'hostel_type': 'ladies',
                'room_type': 'shared',
                'price_per_month': 5800,
                'total_rooms': 16,
                'available_rooms': 3,
                'amenities': ['WiFi', 'Home Mess', 'Laundry', 'Study Table'],
                'rules': ['Curfew 8:00 PM', 'Home-style vegetarian & non-veg meals included'],
                'contact_phone': '+91 9447188990',
                'contact_email': 'devuspg@pulincunnu.in',
                'latitude': 9.463900,
                'longitude': 76.439500,
                'is_verified': True,
            },
            {
                'owner': hostel_owner,
                'name': 'BIG 30 Boys Hostel',
                'description': 'Student-favorite mens hostel near Pulincunnu Junction with gym equipment, rooftop study deck, and fast access to ferry jetty.',
                'address': 'Jetty Link Road, Pulincunnu',
                'area': 'Pulincunnu Jetty',
                'hostel_type': 'mens',
                'room_type': 'shared',
                'price_per_month': 6200,
                'total_rooms': 30,
                'available_rooms': 9,
                'amenities': ['WiFi', 'Mess', 'Laundry', 'Gym', 'Bike Parking'],
                'rules': ['Respect roommates', 'No smoking inside rooms'],
                'contact_phone': '+91 9447177665',
                'contact_email': 'big30@pulincunnu.in',
                'latitude': 9.465100,
                'longitude': 76.444200,
                'is_verified': True,
            },
            {
                'owner': hostel_owner,
                'name': 'Vithuvattickal Riverside PG',
                'description': 'Budget-friendly riverside accommodation near Pamba canal, ideal for final-year project teams.',
                'address': 'Canal Bank Road, Pulincunnu P.O.',
                'area': 'Pamba Canal Bank',
                'hostel_type': 'mens',
                'room_type': 'single',
                'price_per_month': 6800,
                'total_rooms': 14,
                'available_rooms': 4,
                'amenities': ['WiFi', 'Single Rooms', 'Power Backup', 'Parking'],
                'rules': ['Electricity shared on sub-meter', 'Visitor entry until 9:00 PM'],
                'contact_phone': '+91 9447200112',
                'contact_email': 'vithuvattickal@pulincunnu.in',
                'latitude': 9.459000,
                'longitude': 76.434200,
                'is_verified': False,
            },
        ]

        created_hostels = []
        for h_data in hostels_seed:
            h, _ = Hostel.objects.get_or_create(name=h_data['name'], defaults=h_data)
            created_hostels.append(h)

        if created_hostels and not HostelReview.objects.exists():
            HostelReview.objects.create(
                user=student,
                hostel=created_hostels[1],
                rating=4,
                comment='Reliable WiFi for coding assignments and great food. Walkable distance to CUCEK gate.',
            )
            HostelReview.objects.create(
                user=student2,
                hostel=created_hostels[0],
                rating=5,
                comment='Super clean rooms, safe environment, and really helpful warden near CUCEK.',
            )

        # Approved Meetup Spots (FR-69)
        spots_data = [
            ('CUCEK Main Gate Security Booth', 'Front entrance arch on CUCEK Road with 24x7 security visibility.', 'Main Entrance Gate'),
            ('Central Library Porch', 'Shaded seating area outside the CUCEK Central Library.', 'Academic Block – Ground Floor'),
            ('Main Canteen Courtyard', 'Open-air student dining courtyard beside the main building.', 'CUCEK Main Canteen'),
            ('Basketball Court Pavilion', 'Student recreation area right behind the main academic block.', 'Campus Basketball Court'),
        ]
        spots = []
        for name, desc, lm in spots_data:
            s, _ = MeetupSpot.objects.get_or_create(name=name, defaults={'description': desc, 'landmark': lm})
            spots.append(s)

        # Marketplace Deals
        deals_seed = [
            {
                'seller': student,
                'title': 'Engineering Mathematics (B.S. Grewal) — 44th Ed',
                'description': 'Clean hardcover copy used in S1-S4 at CUCEK. Zero torn pages, includes formula bookmark.',
                'category': 'books',
                'listing_type': 'sale',
                'price': 250,
                'condition': 'Like New',
                'location': 'CUCEK Main Block',
                'meetup_spot': spots[1],
            },
            {
                'seller': student2,
                'title': 'Casio fx-991EX ClassWiz Scientific Calculator',
                'description': 'Allowed in CUSAT semester exams. Perfect battery & screen.',
                'category': 'electronics',
                'listing_type': 'sale',
                'price': 950,
                'condition': 'Excellent',
                'location': 'SH Hostel / Main Gate',
                'meetup_spot': spots[0],
            },
            {
                'seller': student,
                'title': 'Mini Drafter + Engineering Drawing Kit',
                'description': 'Full S1/S2 Graphics set available to rent per semester or buy.',
                'category': 'stationary',
                'listing_type': 'rent',
                'price': 150,
                'condition': 'Good',
                'location': 'Manalayil Hostel',
                'availability_start': timezone.now().date(),
                'availability_end': (timezone.now() + timedelta(days=120)).date(),
                'return_terms': 'Return intact after semester university exam.',
                'meetup_spot': spots[2],
            },
            {
                'seller': student2,
                'title': 'Hero Sprint Campus Bicycle (21-Speed)',
                'description': 'Ideal for commuting from Kidangara / Pulincunnu Junction to CUCEK.',
                'category': 'vehicles',
                'listing_type': 'sale',
                'price': 5200,
                'condition': 'Good',
                'location': 'Pulincunnu Junction',
                'meetup_spot': spots[0],
            },
        ]
        for d in deals_seed:
            MarketplaceItem.objects.get_or_create(title=d['title'], defaults=d)

        # Campus Facilities (FR-27)
        facilities_seed = [
            ('CUCEK Main Gate & Security', 'gate', 'Entrance Arch', 'Ground', 'Main campus entrance and visitor desk', '6:00 AM – 9:00 PM', 9.461600, 76.437500, 22, 74),
            ('Main Academic Block (CSE/IT/ECE/EEE/Civil/Mech)', 'academic', 'Main Building', 'Floors 1–4', '4-storey glass-atrium academic building housing all engineering classrooms & faculty rooms', '8:30 AM – 5:00 PM', 9.460810, 76.438000, 50, 44),
            ('Central Computer & Project Labs', 'lab', 'Main Building', 'Floor 2 & 3', 'CSE/IT high-speed computing, IoT, and ECE embedded labs', '9:00 AM – 5:30 PM', 9.460950, 76.438200, 58, 38),
            ('CUCEK Central Library', 'library', 'Main Building', 'Floor 1', 'Reference texts, CUSAT question archives, and quiet reading hall', '9:00 AM – 6:00 PM', 9.460650, 76.437800, 42, 48),
            ('CUCEK Student Canteen', 'canteen', 'Canteen Annex', 'Ground', 'Breakfast, lunch meals, snacks, tea & coffee at student rates', '7:30 AM – 6:30 PM', 9.460200, 76.438450, 70, 62),
            ('Campus Basketball & Sports Court', 'sports', 'Rear Grounds', 'Outdoor', 'Basketball court and evening volleyball / football field', '6:00 AM – 7:00 PM', 9.460400, 76.437300, 34, 65),
            ('First-Aid & Emergency Desk', 'emergency', 'Admin Wing', 'Ground', 'Campus first-aid kit, emergency transport contact (+91 477 270 7500)', '9:00 AM – 5:00 PM', 9.460900, 76.437650, 48, 56),
        ]
        for name, ftype, bldg, flr, desc, hrs, lat, lng, mx, my in facilities_seed:
            CampusFacility.objects.get_or_create(
                name=name,
                defaults={
                    'facility_type': ftype, 'building': bldg, 'floor': flr,
                    'description': desc, 'hours': hrs, 'latitude': lat, 'longitude': lng,
                    'map_x': mx, 'map_y': my,
                },
            )

        # Nearby Places within 5km of CUCEK Pulincunnu
        places_seed = [
            {
                'owner': biz_owner,
                'name': 'MC Bookstall & Student Print Hub',
                'category': 'stationery',
                'description': 'Record books, lab manuals, spiral binding, printouts, and CUSAT engineering guides.',
                'address': 'CUCEK Junction, Pulincunnu',
                'latitude': 9.462200,
                'longitude': 76.437900,
                'phone': '+91 9447556677',
                'opening_hours': {'mon_sat': '8:00 AM – 7:30 PM'},
                'is_verified': True,
                'is_popular': True,
                'source': 'Verified Partner Profile',
            },
            {
                'owner': biz_owner,
                'name': 'Kuttanad Spice Kitchen & Mess',
                'category': 'food',
                'description': 'Affordable Kerala Sadya, fish curry meals, porotta, and student dinner tiffins.',
                'address': 'Pulincunnu Market Road',
                'latitude': 9.464800,
                'longitude': 76.440800,
                'phone': '+91 9447332211',
                'opening_hours': {'daily': '7:30 AM – 9:30 PM'},
                'is_verified': True,
                'is_popular': True,
                'source': 'CUCEK Student Directory',
            },
            {
                'owner': biz_owner,
                'name': 'Backwater Brew Cafe',
                'category': 'cafe',
                'description': 'WiFi study cafe near Pulincunnu Boat Jetty serving cold coffee, shakes, and sandwiches.',
                'address': 'Jetty Road, Pulincunnu',
                'latitude': 9.465900,
                'longitude': 76.443600,
                'phone': '+91 9447668899',
                'opening_hours': {'daily': '9:30 AM – 9:00 PM'},
                'is_verified': True,
                'is_popular': True,
                'source': 'Verified Partner Profile',
            },
            {
                'owner': None,
                'name': 'Guru Stores & Supermart',
                'category': 'groceries',
                'description': 'Hostel groceries, snacks, umbrellas, and daily essentials.',
                'address': 'Temple Road, Pulincunnu',
                'latitude': 9.463400,
                'longitude': 76.439100,
                'opening_hours': {'daily': '7:00 AM – 9:00 PM'},
                'is_verified': False,
                'is_popular': False,
                'source': 'Community Listing',
            },
            {
                'owner': None,
                'name': 'Pulincunnu Community Health Centre',
                'category': 'health',
                'description': 'Primary medical care and pharmacy near Pulincunnu Bridge.',
                'address': 'Hospital Road, Pulincunnu',
                'latitude': 9.467100,
                'longitude': 76.442200,
                'opening_hours': {'daily': '24 Hours Emergency'},
                'is_verified': True,
                'is_popular': False,
                'source': 'Public Health Directory',
            },
            {
                'owner': None,
                'name': 'Pamba River Boat Race Pavilion & Jetty Park',
                'category': 'recreation',
                'description': 'Scenic Kuttanad backwater promenade and Champions Boat League race finish point.',
                'address': 'Pulincunnu Boat Jetty',
                'latitude': 9.466400,
                'longitude': 76.444900,
                'opening_hours': {'daily': '6:00 AM – 8:00 PM'},
                'is_verified': True,
                'is_popular': True,
                'source': 'Kuttanad Local Guide',
            },
            # 10 Iconic Kuttanad & Pulincunnu Heritage Landmarks
            {
                'owner': None,
                'name': "St. Mary's Forane Church (Valiyapally)",
                'category': 'recreation',
                'description': 'Established in 1557 with historic Portuguese-influenced architecture beside the Pamba River; one of Pulincunnu’s most recognisable landmarks.',
                'address': 'Valiyapally Bank, Pulincunnu, Kuttanad',
                'latitude': 9.464600,
                'longitude': 76.445700,
                'opening_hours': {'daily': '6:00 AM – 7:30 PM'},
                'is_verified': True,
                'is_popular': True,
                'source': 'Pulincunnu Heritage Directory',
            },
            {
                'owner': None,
                'name': 'Vattakkayal (Kayalpuram)',
                'category': 'recreation',
                'description': 'Expansive Kuttanad backwater lake famous locally for peaceful sunset views, photography, and village atmosphere.',
                'address': 'Kayalpuram, Pulincunnu, Kuttanad',
                'latitude': 9.452500,
                'longitude': 76.425500,
                'opening_hours': {'daily': 'Open 24 Hours'},
                'is_verified': True,
                'is_popular': True,
                'source': 'Pulincunnu Heritage Directory',
            },
            {
                'owner': None,
                'name': "St. Joseph's Church, Kayalpuram",
                'category': 'recreation',
                'description': 'Important local religious landmark with scenic lakeside surroundings at Kayalpuram.',
                'address': 'Kayalpuram Lakeside, Pulincunnu',
                'latitude': 9.455200,
                'longitude': 76.427800,
                'opening_hours': {'daily': '6:00 AM – 7:00 PM'},
                'is_verified': True,
                'is_popular': False,
                'source': 'Pulincunnu Heritage Directory',
            },
            {
                'owner': None,
                'name': "St. Sebastian's Monastery (Koventha)",
                'category': 'recreation',
                'description': 'Historic CMI religious institution deeply woven into Pulincunnu’s cultural heritage.',
                'address': 'Koventha Road, Pulincunnu',
                'latitude': 9.467500,
                'longitude': 76.443800,
                'opening_hours': {'daily': '6:00 AM – 7:00 PM'},
                'is_verified': True,
                'is_popular': False,
                'source': 'Pulincunnu Heritage Directory',
            },
            {
                'owner': None,
                'name': 'Pamba River & Pulincunnu Backwaters',
                'category': 'recreation',
                'description': 'The heart of Pulincunnu’s landscape featuring traditional houseboats, canals, coconut-lined banks, and Kuttanad village life.',
                'address': 'Pamba Riverfront, Pulincunnu',
                'latitude': 9.466000,
                'longitude': 76.445000,
                'opening_hours': {'daily': 'Open 24 Hours'},
                'is_verified': True,
                'is_popular': True,
                'source': 'Kuttanad Tourism Guide',
            },
            {
                'owner': None,
                'name': 'Pulincunnu Snake Boat Race (Rajiv Gandhi Trophy)',
                'category': 'recreation',
                'description': 'Signature cultural Vallam Kali event on the Pamba River, part of Kerala’s Champions Boat League tradition.',
                'address': 'Pamba Race Course, Pulincunnu',
                'latitude': 9.466800,
                'longitude': 76.445500,
                'opening_hours': {'seasonal': 'CBL Race Season & Evening Promenade'},
                'is_verified': True,
                'is_popular': True,
                'source': 'Kerala Tourism / CBL',
            },
            {
                'owner': None,
                'name': 'Pulincunnu Boat Jetty (SWTD Hub)',
                'category': 'transport',
                'description': 'Traditional public water transport jetty connecting Pulincunnu to Alappuzha and surrounding Kuttanad canals.',
                'address': 'Pulincunnu Jetty Road',
                'latitude': 9.466300,
                'longitude': 76.444800,
                'opening_hours': {'daily': '6:00 AM – 8:30 PM'},
                'is_verified': True,
                'is_popular': True,
                'source': 'SWTD Kerala / Local Guide',
            },
            {
                'owner': None,
                'name': 'Koyical Bhadrakali Temple',
                'category': 'recreation',
                'description': 'Traditional Hindu temple featuring classic Kerala architecture and annual village festivals.',
                'address': 'Koyical, Pulincunnu',
                'latitude': 9.462800,
                'longitude': 76.441800,
                'opening_hours': {'daily': '5:30 AM – 11:00 AM, 5:00 PM – 8:00 PM'},
                'is_verified': True,
                'is_popular': False,
                'source': 'Pulincunnu Heritage Directory',
            },
            {
                'owner': None,
                'name': 'Thuravasserry Bridge',
                'category': 'recreation',
                'description': 'Scenic waterway bridge connecting Pulincunnu village zones across characteristic Kuttanad canals.',
                'address': 'Thuravasserry, Pulincunnu',
                'latitude': 9.458800,
                'longitude': 76.449000,
                'opening_hours': {'daily': 'Open 24 Hours'},
                'is_verified': True,
                'is_popular': False,
                'source': 'Pulincunnu Heritage Directory',
            },
            {
                'owner': None,
                'name': "St. Anthony's Church, Kayalpuram",
                'category': 'recreation',
                'description': 'Historic local parish church reflecting Kayalpuram’s riverside cultural heritage.',
                'address': 'Kayalpuram, Kuttanad',
                'latitude': 9.451800,
                'longitude': 76.423500,
                'opening_hours': {'daily': '6:00 AM – 7:00 PM'},
                'is_verified': True,
                'is_popular': False,
                'source': 'Pulincunnu Heritage Directory',
            },
        ]
        created_places = []
        for p in places_seed:
            b, _ = Business.objects.get_or_create(name=p['name'], defaults=p)
            created_places.append(b)

        if created_places:
            Offer.objects.get_or_create(
                business=created_places[0],
                title='15% Off Spiral Binding & Lab Manuals',
                defaults={
                    'description': 'Show your CUCEK student ID or Campus Connect verified badge for 15% off bulk print & binding.',
                    'terms': 'Valid on 20+ pages printout or lab record binding.',
                    'discount_badge': '15% OFF',
                    'start_date': timezone.now().date() - timedelta(days=5),
                    'end_date': timezone.now().date() + timedelta(days=60),
                },
            )
            Offer.objects.get_or_create(
                business=created_places[2],
                title='Student Study Combo — Iced Coffee + Sandwich ₹99',
                defaults={
                    'description': 'Weekday evening combo with free WiFi seating.',
                    'terms': 'Mon–Fri, 3:30 PM – 7:30 PM.',
                    'discount_badge': '₹99 COMBO',
                    'start_date': timezone.now().date() - timedelta(days=5),
                    'end_date': timezone.now().date() + timedelta(days=45),
                },
            )
            if not PlaceReview.objects.exists():
                PlaceReview.objects.create(
                    user=student,
                    business=created_places[0],
                    rating=5,
                    comment='Fastest printout spot right outside CUCEK before lab submissions!',
                )
                PlaceReview.objects.create(
                    user=student2,
                    business=created_places[2],
                    rating=4,
                    comment='Great view of Pamba backwaters and reliable WiFi for project work.',
                )

        # Static Transit Stops & Schedules (FR-26)
        stop_bus, _ = BusStop.objects.get_or_create(
            name='CUCEK Gate / Kidangara-Mankombu Bus Stop',
            defaults={'mode': 'bus', 'latitude': 9.461900, 'longitude': 76.437300, 'routes': ['KSRTC-ALPY', 'CKY-EXP']},
        )
        BusSchedule.objects.get_or_create(
            bus_stop=stop_bus,
            route_number='KSRTC-ALPY',
            destination='Alappuzha KSRTC Stand (via Mankombu)',
            defaults={'arrival_times': ['07:45', '08:30', '09:20', '12:15', '15:30', '16:45', '17:40']},
        )
        BusSchedule.objects.get_or_create(
            bus_stop=stop_bus,
            route_number='CKY-EXP',
            destination='Changanassery Railway & Bus Hub (via Kidangara)',
            defaults={'arrival_times': ['08:05', '09:10', '11:30', '13:45', '16:35', '17:55']},
        )

        stop_jetty, _ = BusStop.objects.get_or_create(
            name='Pulincunnu SWTD Boat Jetty',
            defaults={'mode': 'ferry', 'latitude': 9.466300, 'longitude': 76.444800, 'routes': ['SWTD-F1', 'SWTD-F3']},
        )
        BusSchedule.objects.get_or_create(
            bus_stop=stop_jetty,
            route_number='SWTD-F1',
            destination='Alappuzha Main Boat Jetty (Backwater Ferry)',
            defaults={'arrival_times': ['07:15', '09:00', '11:15', '14:30', '17:00']},
        )

        # Canteen & Menu
        canteen, _ = Canteen.objects.get_or_create(
            name='CUCEK Main Student Canteen',
            defaults={
                'description': 'Official campus canteen serving fresh Kerala breakfast, afternoon meals, and evening snacks.',
                'latitude': 9.460200,
                'longitude': 76.438450,
                'opening_hours': {'mon_sat': '7:30 AM – 6:30 PM'},
                'contact_phone': '+91 477 270 7501',
            },
        )
        if not canteen.menu_items.exists():
            for name, price, cat, veg in [
                ('Puttu & Kadala Curry', 45, 'Breakfast', True),
                ('Masala Dosa & Sambar', 50, 'Breakfast', True),
                ('Kerala Meals (Oonu)', 65, 'Lunch', True),
                ('Chicken Biryani', 110, 'Lunch', False),
                ('Parippuvada & Pazhampori', 15, 'Snacks', True),
                ('Fresh Lime / Tea', 12, 'Beverages', True),
            ]:
                MenuItem.objects.create(canteen=canteen, name=name, price=price, category=cat, is_veg=veg)

        # Events, Notices, Clubs
        events_seed = [
            {
                'title': 'Sattva & HackCUCEK 2027',
                'description': '24-hour student hackathon, robotics showcase, and open-source sprints organized by CUCEK tech clubs.',
                'event_type': 'technical',
                'organizer': organizer,
                'organizer_label': 'IEEE & TinkerHub CUCEK',
                'venue': 'CUCEK Main Auditorium',
                'start_date': timezone.now() + timedelta(days=12),
                'end_date': timezone.now() + timedelta(days=13),
                'max_participants': 220,
                'registration_fee': 0,
                'registration_instructions': 'RSVP online and bring your student ID card at Main Building desk.',
                'contact_email': 'ieee@ug.cusat.ac.in',
                'contact_phone': '+91 9847011223',
            },
            {
                'title': 'Kuttanad Cultural & Music Evening',
                'description': 'Live campus band, folk performances, and food stalls at the rear grounds.',
                'event_type': 'cultural',
                'organizer': organizer,
                'organizer_label': 'CUCEK Arts Club',
                'venue': 'CUCEK Basketball Court & Open Grounds',
                'start_date': timezone.now() + timedelta(days=20),
                'end_date': timezone.now() + timedelta(days=20, hours=5),
                'max_participants': 350,
                'registration_fee': 0,
                'registration_instructions': 'Open to all CUCEK students; RSVP for priority seating.',
                'contact_email': 'arts@ug.cusat.ac.in',
                'contact_phone': '+91 9847099887',
            },
            {
                'title': 'Inter-Department Football & Basketball League',
                'description': 'CSE, IT, ECE, EEE, Mech, Civil & MCA knockout tournament.',
                'event_type': 'sports',
                'organizer': organizer,
                'organizer_label': 'CUCEK Sports Council',
                'venue': 'CUCEK Rear Sports Ground',
                'start_date': timezone.now() + timedelta(days=7),
                'end_date': timezone.now() + timedelta(days=9),
                'max_participants': 140,
                'registration_fee': 0,
                'registration_instructions': 'Register as participant or spectator.',
                'contact_email': 'sports@ug.cusat.ac.in',
                'contact_phone': '+91 9447122334',
            },
        ]
        for e in events_seed:
            Event.objects.get_or_create(title=e['title'], defaults=e)

        notices_seed = [
            ('KSRTC Special Morning Feeder Bus from Alappuzha', 'Additional 7:55 AM feeder bus via Mankombu running Monday–Friday for morning lab hours.', 'hostel', 'CUCEK Student Transport Desk', True),
            ('TinkerHub Build Weekend — Project Registration Open', 'Submit hardware or web ideas before Friday 6 PM at the CSE Lab lobby.', 'circular', 'TinkerHub CUCEK', False),
            ('Even Semester Lab Schedule & Library Extended Hours', 'Central Library open until 7:00 PM during university project evaluations.', 'academic', 'Student Academic Info', False),
        ]
        for title, content, cat, src, pin in notices_seed:
            Notice.objects.get_or_create(
                title=title,
                defaults={'content': content, 'category': cat, 'source': src, 'is_pinned': pin, 'author': organizer},
            )

        clubs_seed = [
            ('IEEE Student Branch CUCEK', 'Advancing technology & peer workshops', 'Weekly robotics, AI, and research paper reading groups in Room 204.', 'Technical', 'ieee@ug.cusat.ac.in', 'Wednesdays 4:30 PM'),
            ('TinkerHub CUCEK', 'Learn by building real software & hardware', 'Open-source hack nights, React/Django study jams, and mentor sprints.', 'Technical', 'tinkerhub@ug.cusat.ac.in', 'Fridays 4:15 PM'),
            ('NSS Unit CUCEK', 'Community service across Kuttanad', 'Flood resilience drives, rural digital literacy, and campus greening.', 'Social', 'nss@ug.cusat.ac.in', 'Saturdays 10:00 AM'),
            ('CUCEK Music & Arts Collective', 'Music, theatre, photography & fest production', 'Jam sessions on the basketball court steps every Thursday.', 'Cultural', 'arts@ug.cusat.ac.in', 'Thursdays 4:30 PM'),
        ]
        for name, tag, desc, cat, contact, sched in clubs_seed:
            Club.objects.get_or_create(
                name=name,
                defaults={'tagline': tag, 'description': desc, 'category': cat, 'lead_contact': contact, 'meeting_schedule': sched},
            )

        # Community Forum, Lost & Found, Shared Rides
        if not ForumPost.objects.exists():
            p1 = ForumPost.objects.create(
                author=student,
                topic='travel',
                title='Best morning ferry + bus combo from Alappuzha to CUCEK?',
                body='Hey juniors! The 7:15 AM SWTD boat to Pulincunnu Jetty or the 7:45 AM KSRTC via Mankombu reaches well before 9:30 AM classes.',
                upvotes=14,
            )
            ForumComment.objects.create(post=p1, author=student2, body='Confirmed! The ferry is super scenic too when the weather is clear.')

        if not LostFoundItem.objects.exists():
            LostFoundItem.objects.create(
                poster=student2,
                mode='found',
                title='Blue Boat Wireless Earbuds Case near Library',
                description='Found a dark blue earbuds charging case on the first-floor library table after afternoon session.',
                location='CUCEK Central Library',
                item_date=timezone.now().date(),
                contact_note='Meet at Central Library desk or call +91 9847099887',
            )

        if not SharedRide.objects.exists():
            SharedRide.objects.create(
                poster=student,
                origin='CUCEK Main Gate, Pulincunnu',
                destination='Changanassery Railway Station',
                departure_time=timezone.now() + timedelta(days=2, hours=4),
                seats_total=3,
                vehicle_note='Auto / cab split among verified students (settled offline, no app fares)',
            )

        # CUCEK Faculty Directory (62 faculty across 8 departments)
        faculty_seed = [
            # Applied Science & Humanities
            (60, 'Prof. Dr. Asaletha R', 'Professor', 'Applied Science & Humanities', ''),
            (63, 'Ms. Chetana Sara Chacko', 'Assistant Professor', 'Applied Science & Humanities', ''),
            (62, 'Mr. Deva Dutt M', 'Assistant Professor', 'Applied Science & Humanities', ''),
            (64, 'Mr. Geoffrey Stan Thomas', 'Assistant Professor', 'Applied Science & Humanities', ''),
            (109, 'Ms. Megha Prathap', 'Assistant Professor', 'Applied Science & Humanities', ''),
            (65, 'Ms. Parvathy R', 'Assistant Professor', 'Applied Science & Humanities', ''),
            (55, 'Ms. Revathi Sachin A S', 'Assistant Professor', 'Applied Science & Humanities', ''),
            (115, 'Ms. Ann Susan Skaria', 'Assistant Professor', 'Applied Science & Humanities', ''),
            # Civil Engineering
            (30, 'Prof. Dr. Sunilkumar N', 'Professor', 'Civil Engineering', 'Hails from Narakathara in Kuttanad, a Globally Important Agricultural Heritage System (GIAHS).'),
            (31, 'Ms. Minimole A', 'Associate Professor', 'Civil Engineering', ''),
            (32, 'Mrs. Prajeesha M.P', 'Assistant Professor', 'Civil Engineering', ''),
            (33, 'Ms. Aimy Rose Joy', 'Assistant Professor', 'Civil Engineering', ''),
            (34, 'Mrs. Selma James', 'Assistant Professor', 'Civil Engineering', ''),
            (35, 'Ms. Harsha B', 'Assistant Professor', 'Civil Engineering', ''),
            (113, 'Ms. Sreelekshmi M', 'Assistant Professor', 'Civil Engineering', ''),
            (114, 'Ms. Ann Sophie T S A', 'Assistant Professor', 'Civil Engineering', ''),
            (118, 'Ms. Vidya Vijayan', 'Assistant Professor', 'Civil Engineering', ''),
            (119, 'Ms. Anjanamol Jose', 'Assistant Professor', 'Civil Engineering', ''),
            # Computer Applications
            (56, 'Ms. Deepa Nair', 'Assistant Professor', 'Computer Applications', ''),
            (58, 'Ms. Radhika B', 'Assistant Professor', 'Computer Applications', ''),
            (59, 'Ms. Riya Rasheed', 'Assistant Professor', 'Computer Applications', ''),
            (57, 'Ms. Divya G', 'Assistant Professor', 'Computer Applications', ''),
            # Computer Science & Engineering
            (45, 'Prof. Dr. Preetha Mathew K', 'Professor', 'Computer Science & Engineering', ''),
            (46, 'Mrs. Bindu P Kalakkalparambil', 'Associate Professor', 'Computer Science & Engineering', ''),
            (47, 'Mr. Manoj Kumar P', 'Assistant Professor', 'Computer Science & Engineering', ''),
            (48, 'Mrs. Anitha Mary M O Chacko', 'Assistant Professor', 'Computer Science & Engineering', ''),
            (49, 'Ms. Aswathy V Shaji', 'Assistant Professor', 'Computer Science & Engineering', ''),
            (50, 'Ms. Amritha Mary Davis', 'Assistant Professor', 'Computer Science & Engineering', ''),
            (51, 'Ms. Jeena Jacob', 'Assistant Professor', 'Computer Science & Engineering', ''),
            (52, 'Ms. Vidya Muraleedharan', 'Assistant Professor', 'Computer Science & Engineering', ''),
            (53, 'Ms. Neethu George', 'Assistant Professor', 'Computer Science & Engineering', ''),
            # Electrical & Electronics Engineering
            (73, 'Prof. Dr. Shiny Paul', 'Professor', 'Electrical & Electronics Engineering', 'Professor and Head of Electrical & Electronics Engineering Division of CUCEK.'),
            (71, 'Mr. Sajan Joseph', 'Associate Professor', 'Electrical & Electronics Engineering', ''),
            (70, 'Dr. Priya R Krishnan', 'Associate Professor', 'Electrical & Electronics Engineering', ''),
            (66, 'Ms. Raji Reghunathan', 'Assistant Professor', 'Electrical & Electronics Engineering', ''),
            (72, 'Ms. Geethu Zacharia', 'Assistant Professor', 'Electrical & Electronics Engineering', ''),
            (69, 'Ms. Mariyam Ann Abraham', 'Assistant Professor', 'Electrical & Electronics Engineering', ''),
            (68, 'Mr. Nikhil Remanan', 'Assistant Professor', 'Electrical & Electronics Engineering', ''),
            (67, 'Mr. Sankaran Nampoothiri K', 'Assistant Professor', 'Electrical & Electronics Engineering', 'Distinguished academician and technical consultant with over 16 years of engineering experience.'),
            (120, 'Ms. Keerthi Susan John', 'Assistant Professor', 'Electrical & Electronics Engineering', ''),
            (121, 'Ms. Soubhagya J', 'Assistant Professor', 'Electrical & Electronics Engineering', ''),
            # Electronics & Communication Engineering
            (10, 'Prof. Dr. Manoj V J', 'Professor', 'Electronics & Communication Engineering', ''),
            (11, 'Dr. Anilkumar K. K.', 'Associate Professor', 'Electronics & Communication Engineering', 'Associate Professor in Electronics and Communication Engineering at CUCEK.'),
            (12, 'Ms. Jaya Sukes', 'Assistant Professor', 'Electronics & Communication Engineering', ''),
            (13, 'Mr. Sujith P S', 'Assistant Professor', 'Electronics & Communication Engineering', ''),
            (14, 'Dr. V T Gopakumar', 'Assistant Professor', 'Electronics & Communication Engineering', ''),
            (20, 'Mrs. Cinora M', 'Assistant Professor', 'Electronics & Communication Engineering', ''),
            (17, 'Dr. Lakshmi S Panicker', 'Assistant Professor', 'Electronics & Communication Engineering', ''),
            (18, 'Ms. Arya S', 'Assistant Professor', 'Electronics & Communication Engineering', ''),
            (19, 'Ms. Shari R', 'Assistant Professor', 'Electronics & Communication Engineering', ''),
            (104, 'Ms. Sneha Namboodiri', 'Assistant Professor', 'Electronics & Communication Engineering', ''),
            (111, 'Ms. Parvathy Harikumar', 'Assistant Professor', 'Electronics & Communication Engineering', ''),
            (112, 'Mrs. Aswathy Elma Aby', 'Assistant Professor', 'Electronics & Communication Engineering', ''),
            (116, 'Mr. Mohammed Sherief S.', 'Assistant Professor', 'Electronics & Communication Engineering', ''),
            (117, 'Mrs. Sreelekshmy V', 'Assistant Professor', 'Electronics & Communication Engineering', ''),
            # Information Technology
            (39, 'Dr. Jayaprabha P', 'Associate Professor', 'Information Technology', 'Associate Professor in the Department of Information Technology at CUCEK.'),
            (40, 'Prof. Dr. Harikrishnan D', 'Professor', 'Information Technology', ''),
            (41, 'Mrs. Santhi Krishna M S', 'Assistant Professor', 'Information Technology', ''),
            (42, 'Ms. Athira K R', 'Assistant Professor', 'Information Technology', ''),
            (43, 'Mrs. Jesna A', 'Assistant Professor', 'Information Technology', ''),
            (44, 'Ms. Keerthimol P P', 'Assistant Professor', 'Information Technology', ''),
            # Mechanical Engineering
            (90, 'Mr. Thomas T', 'Associate Professor', 'Mechanical Engineering', ''),
        ]
        for pid, name, desig, dept, bio in faculty_seed:
            FacultyMember.objects.get_or_create(
                profile_id=pid,
                defaults={
                    'name': name,
                    'designation': desig,
                    'department': dept,
                    'bio': bio,
                    'profile_url': f'https://cucek.cusat.ac.in/faculty-profile.php?id={pid}',
                },
            )

        self.stdout.write(self.style.SUCCESS('CUCEK Pulincunnu sample data populated!'))
