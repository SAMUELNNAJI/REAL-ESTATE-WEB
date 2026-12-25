from django.db import migrations


TITLE = 'Renting in Port Harcourt: a practical guide for first-timers'
OLD_INTRO = (
    "Renting a home in Port Harcourt works differently from renting in the UK, "
    "the US, or most of West Africa's other major cities. Understanding the "
    'conventions upfront saves a great deal of time, money, and frustration.'
)
NEW_INTRO = (
    'Renting a home in Port Harcourt has its own conventions. Understanding '
    'the process upfront saves a great deal of time, money, and frustration.'
)


def localize_rental_guide(apps, schema_editor):
    blog_post = apps.get_model('homebuyer', 'BlogPost')
    for post in blog_post.objects.filter(title=TITLE, content__contains=OLD_INTRO):
        post.content = post.content.replace(OLD_INTRO, NEW_INTRO)
        post.save(update_fields=['content'])


def restore_rental_guide(apps, schema_editor):
    blog_post = apps.get_model('homebuyer', 'BlogPost')
    for post in blog_post.objects.filter(title=TITLE, content__contains=NEW_INTRO):
        post.content = post.content.replace(NEW_INTRO, OLD_INTRO)
        post.save(update_fields=['content'])


class Migration(migrations.Migration):
    dependencies = [
        ('homebuyer', '0008_rebrand_blog_author'),
    ]

    operations = [
        migrations.RunPython(localize_rental_guide, restore_rental_guide),
    ]
