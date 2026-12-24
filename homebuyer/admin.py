from django.contrib import admin

from .models import Property


@admin.register(Property)
class PropertyAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'location',
        'property_type',
        'listing_type',
        'price',
        'status',
        'created_at',
    )
    list_filter = ('status', 'property_type', 'listing_type', 'featured')
    search_fields = ('title', 'address', 'location')
    readonly_fields = ('created_at', 'updated_at')
