from django.db import migrations
from django.utils.text import slugify


DEFAULT_CATEGORIES = (
    'T-shirts',
    'Polo Shirts',
    'Hoodies',
    'Sweatshirts',
    'Jeans',
    'Trousers',
    'Sneakers',
    'Watches',
    'Belts',
)


def add_default_categories(apps, schema_editor):
    Category = apps.get_model('store', 'Category')
    for name in DEFAULT_CATEGORIES:
        Category.objects.get_or_create(
            slug=slugify(name),
            defaults={'name': name, 'is_active': True},
        )


class Migration(migrations.Migration):

    dependencies = [
        ('store', '0004_newslettersubscriber'),
    ]

    operations = [
        migrations.RunPython(add_default_categories, migrations.RunPython.noop),
    ]
