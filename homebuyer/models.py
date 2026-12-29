from django.conf import settings
from django.db import models
from django.utils.text import slugify


class Property(models.Model):
    class PropertyType(models.TextChoices):
        HOUSE = 'house', 'House'
        APARTMENT = 'apartment', 'Apartment'
        LAND = 'land', 'Land'
        COMMERCIAL = 'commercial', 'Commercial'

    class ListingType(models.TextChoices):
        SALE = 'sale', 'For sale'
        RENT = 'rent', 'For rent'

    class Status(models.TextChoices):
        DRAFT = 'draft', 'Draft'
        AVAILABLE = 'available', 'Available'
        UNDER_OFFER = 'under_offer', 'Under offer'
        SOLD = 'sold', 'Sold'
        RENTED = 'rented', 'Rented'

    title = models.CharField(max_length=180)
    address = models.CharField(max_length=255)
    location = models.CharField(max_length=120)
    property_type = models.CharField(
        max_length=20,
        choices=PropertyType.choices,
        default=PropertyType.HOUSE,
    )
    listing_type = models.CharField(
        max_length=10,
        choices=ListingType.choices,
        default=ListingType.SALE,
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.AVAILABLE,
    )
    price = models.DecimalField(max_digits=15, decimal_places=2)
    bedrooms = models.PositiveSmallIntegerField(default=0)
    bathrooms = models.PositiveSmallIntegerField(default=0)
    area_sqm = models.DecimalField(max_digits=9, decimal_places=2, default=0)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='properties/%Y/%m/', blank=True, null=True)
    featured = models.BooleanField(default=False)
    in_estate = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('-created_at',)

    def __str__(self):
        return self.title

    @property
    def filter_categories(self):
        if self.property_type == self.PropertyType.APARTMENT:
            return 'apartments'
        estate_tag = 'estates' if self.in_estate else 'off-estate'
        if self.property_type == self.PropertyType.HOUSE:
            return f'villas {estate_tag}'
        return estate_tag


class SavedProperty(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='saved_properties',
    )
    property_ref = models.ForeignKey(
        Property,
        on_delete=models.CASCADE,
        related_name='saved_by',
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('-created_at',)
        constraints = [
            models.UniqueConstraint(
                fields=('user', 'property_ref'),
                name='unique_saved_property_per_user',
            ),
        ]

    def __str__(self):
        return f'{self.property_ref} saved by {self.user}'


class BlogPost(models.Model):
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    category = models.CharField(max_length=60, default='LOCAL GUIDE')
    read_time_minutes = models.PositiveSmallIntegerField(default=5)
    excerpt = models.TextField(max_length=400)
    content = models.TextField()
    cover_image = models.ImageField(upload_to='blogs/%Y/%m/', blank=True, null=True)
    author_name = models.CharField(max_length=120, default='Spers Properties Team')
    featured = models.BooleanField(default=False)
    published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('-created_at',)

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.title)[:200] or 'post'
            slug = base_slug
            counter = 1
            while BlogPost.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                counter += 1
                slug = f'{base_slug}-{counter}'
            self.slug = slug
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title

    @property
    def filter_categories(self):
        if self.property_type == self.PropertyType.APARTMENT:
            return 'apartments'
        estate_tag = 'estates' if self.in_estate else 'off-estate'
        if self.property_type == self.PropertyType.HOUSE:
            return f'villas {estate_tag}'
        return estate_tag


class BlogComment(models.Model):
    post = models.ForeignKey(
        BlogPost,
        on_delete=models.CASCADE,
        related_name='comments',
    )
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='replies',
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='blog_comments',
    )
    author_name = models.CharField(max_length=120)
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('created_at',)

    def __str__(self):
        return f'Comment by {self.author_name} on {self.post_id}'


class HomebuyerProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='homebuyer_profile',
    )
    whatsapp_number = models.CharField(max_length=30, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def whatsapp_digits(self):
        digits = ''.join(ch for ch in self.whatsapp_number if ch.isdigit())
        if digits.startswith('0') and len(digits) == 11:
            digits = f'234{digits[1:]}'
        return digits

    def __str__(self):
        return f'{self.user} ({self.whatsapp_number})'


class NewsletterSubscriber(models.Model):
    email = models.EmailField(unique=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('-created_at',)

    def __str__(self):
        return self.email


class PropertyVideo(models.Model):
    title = models.CharField(max_length=180)
    location = models.CharField(max_length=180, blank=True)
    property_ref = models.ForeignKey(
        Property,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='videos',
    )
    video = models.FileField(upload_to='property_videos/%Y/%m/', blank=True)
    video_url = models.URLField(blank=True)
    poster = models.ImageField(upload_to='property_videos/posters/%Y/%m/', blank=True, null=True)
    poster_url = models.URLField(blank=True)
    caption = models.TextField(max_length=320, blank=True)
    published = models.BooleanField(default=True)
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('order', '-created_at')

    def get_video_url(self):
        if self.video:
            return self.video.url
        return self.video_url

    def get_poster_url(self):
        if self.poster:
            return self.poster.url
        if self.poster_url:
            return self.poster_url
        if self.property_ref and self.property_ref.image:
            return self.property_ref.image.url
        return ''

    def __str__(self):
        return self.title


class ContactInquiry(models.Model):
    name = models.CharField(max_length=150)
    email = models.EmailField()
    topic = models.CharField(max_length=120)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('-created_at',)

    def __str__(self):
        return f'{self.name} — {self.topic}'


class TourChatThread(models.Model):
    class Status(models.TextChoices):
        OPEN = 'open', 'Open'
        SCHEDULED = 'scheduled', 'Tour scheduled'
        CLOSED = 'closed', 'Closed'

    homebuyer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='tour_chats',
    )
    property_ref = models.ForeignKey(
        Property,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tour_chats',
    )
    property_title = models.CharField(max_length=180)
    property_location = models.CharField(max_length=180, blank=True)
    property_price = models.CharField(max_length=80, blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.OPEN,
    )
    last_buyer_reminder_at = models.DateTimeField(null=True, blank=True)
    last_admin_alert_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('-updated_at',)

    def __str__(self):
        return f'{self.property_title} — {self.homebuyer}'


class TourChatMessage(models.Model):
    thread = models.ForeignKey(
        TourChatThread,
        on_delete=models.CASCADE,
        related_name='messages',
    )
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='sent_tour_messages',
    )
    is_admin_reply = models.BooleanField(default=False)
    body = models.TextField(blank=True)
    attachment = models.FileField(upload_to='tour_chats/%Y/%m/', blank=True, null=True)
    attachment_name = models.CharField(max_length=255, blank=True)
    attachment_kind = models.CharField(max_length=20, blank=True)
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('created_at',)

    def __str__(self):
        return f'Message #{self.pk} on {self.thread_id}'