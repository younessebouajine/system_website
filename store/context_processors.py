from .models import Category


def store_categories(request):
    stored_cart = request.session.get('store_cart', {})
    cart_count = 0
    if isinstance(stored_cart, dict):
        for quantity in stored_cart.values():
            if isinstance(quantity, int) and quantity > 0:
                cart_count += quantity
    return {
        'navigation_categories': Category.objects.filter(is_active=True).order_by('name'),
        'store_cart_count': cart_count,
    }
