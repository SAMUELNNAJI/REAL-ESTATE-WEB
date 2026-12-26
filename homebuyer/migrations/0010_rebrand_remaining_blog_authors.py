from django.db import migrations


def rebrand_remaining_blog_authors(apps, schema_editor):
    blog_post = apps.get_model('homebuyer', 'BlogPost')
    blog_post.objects.filter(author_name__istartswith='Norvel').update(
        author_name='Spers Properties Team'
    )


class Migration(migrations.Migration):

    dependencies = [
        ('homebuyer', '0009_localize_rental_guide'),
    ]

    operations = [
        migrations.RunPython(
            rebrand_remaining_blog_authors,
            migrations.RunPython.noop,
        ),
    ]
