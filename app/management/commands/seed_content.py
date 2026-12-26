from django.core.management.base import BaseCommand

from homebuyer.models import BlogPost, Property

SEED_PROPERTIES = [
    {
        'title': 'Rumueprikom Villa',
        'defaults': {
            'address': '14 Rumueprikom Road',
            'location': 'Old GRA, Port Harcourt',
            'property_type': Property.PropertyType.HOUSE,
            'listing_type': Property.ListingType.SALE,
            'status': Property.Status.AVAILABLE,
            'price': 685000000,
            'bedrooms': 5,
            'bathrooms': 6,
            'area_sqm': 620,
            'description': 'Private luxury villa with landscaped courtyard in Old GRA.',
            'featured': True,
        },
    },
    {
        'title': 'Azubuogu Residence',
        'defaults': {
            'address': '8 Peter Odili Road',
            'location': 'Peter Odili Road, Port Harcourt',
            'property_type': Property.PropertyType.LAND,
            'listing_type': Property.ListingType.SALE,
            'status': Property.Status.AVAILABLE,
            'price': 920000000,
            'bedrooms': 6,
            'bathrooms': 7,
            'area_sqm': 910,
            'description': 'Spacious waterfront estate with private security.',
            'featured': True,
        },
    },
    {
        'title': 'Woji Glass House',
        'defaults': {
            'address': '22 Woji Avenue',
            'location': 'Woji, Port Harcourt',
            'property_type': Property.PropertyType.COMMERCIAL,
            'listing_type': Property.ListingType.SALE,
            'status': Property.Status.AVAILABLE,
            'price': 385000000,
            'bedrooms': 4,
            'bathrooms': 5,
            'area_sqm': 480,
            'description': 'Contemporary glass-front residence in Woji.',
            'featured': True,
        },
    },
    {
        'title': 'GRA Garden Retreat',
        'defaults': {
            'address': '5 Forces Avenue',
            'location': 'Old GRA, Port Harcourt',
            'property_type': Property.PropertyType.HOUSE,
            'listing_type': Property.ListingType.RENT,
            'status': Property.Status.AVAILABLE,
            'price': 8500000,
            'bedrooms': 5,
            'bathrooms': 5,
            'area_sqm': 540,
            'description': 'Quiet garden home available for annual lease.',
            'featured': False,
        },
    },
    {
        'title': 'Sky Residence 4801',
        'defaults': {
            'address': '19 GRA Phase 2 Crescent',
            'location': 'GRA Phase 2, Port Harcourt',
            'property_type': Property.PropertyType.APARTMENT,
            'listing_type': Property.ListingType.SALE,
            'status': Property.Status.AVAILABLE,
            'price': 820000000,
            'bedrooms': 4,
            'bathrooms': 5,
            'area_sqm': 520,
            'description': 'Penthouse residence with private lift access.',
            'featured': True,
        },
    },
]

SEED_BLOGS = [
    {
        'title': 'A local guide to finding your rhythm in Port Harcourt',
        'defaults': {
            'category': 'LOCAL GUIDE',
            'read_time_minutes': 8,
            'author_name': 'Spers Local Team',
            'excerpt': (
                'From the leafy streets of Old GRA to the easy pace of Woji, '
                'get to know the details that make each neighbourhood feel like home.'
            ),
            'content': (
                'Port Harcourt offers distinct residential pockets for every stage of life. '
                'Old GRA blends mature trees and quiet avenues with proximity to central offices, '
                'while Woji and Peter Odili Road offer newer modern developments and convenient commutes.'
            ),
            'featured': True,
            'published': True,
        },
    },
    {
        'title': 'Seven details worth noticing at your next viewing',
        'defaults': {
            'category': 'HOME NOTES',
            'read_time_minutes': 5,
            'author_name': 'Spers Advisory',
            'excerpt': (
                'A considered checklist for looking beyond the first impression '
                'and asking better questions.'
            ),
            'content': (
                'When walking a home, pay close attention to natural light throughout the day, '
                'water pressure, drainage, security access, and neighbourhood noise levels. '
                'Our advisors walk every property beforehand so you have clear answers.'
            ),
            'featured': False,
            'published': True,
        },
    },
    {
        'title': 'Old GRA, Woji or Peter Odili? Finding your fit',
        'defaults': {
            'category': 'NEIGHBOURHOODS',
            'read_time_minutes': 6,
            'author_name': 'Spers Local Team',
            'excerpt': (
                'Three distinct pockets of Port Harcourt, and what everyday life '
                'can look like in each.'
            ),
            'content': (
                'Choosing a neighbourhood is just as important as choosing the house itself. '
                'Compare commute times, school access, and architectural character across Old GRA, '
                'Woji, and Peter Odili Road.'
            ),
            'featured': False,
            'published': True,
        },
    },
]


class Command(BaseCommand):
    help = 'Seed initial properties and blog posts without duplicating existing records.'

    def handle(self, *args, **options):
        created_props = 0
        for item in SEED_PROPERTIES:
            _, created = Property.objects.get_or_create(
                title=item['title'],
                defaults=item['defaults'],
            )
            if created:
                created_props += 1

        created_blogs = 0
        for item in SEED_BLOGS:
            _, created = BlogPost.objects.get_or_create(
                title=item['title'],
                defaults=item['defaults'],
            )
            if created:
                created_blogs += 1

        self.stdout.write(
            self.style.SUCCESS(
                f'Seed complete: {created_props} properties added, {created_blogs} blogs added.'
            )
        )
