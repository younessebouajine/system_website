import json
from decimal import Decimal, InvalidOperation
from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth import get_user_model, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from django.conf import settings
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Avg, Count, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import CheckoutForm, CustomerProfileForm, NewsletterForm, ProductReviewForm, SignUpForm
from .models import (
    Category,
    CustomerProfile,
    NewsletterSubscriber,
    Order,
    OrderItem,
    Product,
    ProductColor,
    ProductReview,
    ProductSize,
    Wishlist,
)


def _safe_redirect(request, destination, fallback):
    if destination and url_has_allowed_host_and_scheme(
        destination,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return redirect(destination)
    return redirect(fallback)


def _cart_key(product_id, size='', color=''):
    return json.dumps([product_id, size, color], separators=(',', ':'))


def _decode_cart_key(key):
    if not isinstance(key, str):
        return None
    try:
        values = json.loads(key)
        if not isinstance(values, list) or len(values) != 3:
            return None
        product_id = int(values[0])
        size = str(values[1])
        color = str(values[2])
    except (ValueError, TypeError):
        return None
    if product_id < 1:
        return None
    return product_id, size, color


def _variant_is_valid(product, size, color):
    sizes = product.sizes.all()
    colors = product.colors.all()
    size_valid = sizes.filter(size=size).exists() if sizes.exists() else not size
    color_valid = colors.filter(color_name=color).exists() if colors.exists() else not color
    return size_valid and color_valid


def _get_cart(request):
    stored_cart = request.session.get('store_cart', {})
    if not isinstance(stored_cart, dict):
        request.session['store_cart'] = {}
        return []

    items = []
    cleaned_cart = {}
    product_totals = {}
    for key, raw_quantity in stored_cart.items():
        decoded = _decode_cart_key(key)
        if decoded is None:
            continue
        try:
            quantity = int(raw_quantity)
        except (ValueError, TypeError):
            continue
        if quantity < 1:
            continue

        product_id, size, color = decoded
        product = Product.objects.filter(pk=product_id).first()
        if product is None:
            continue

        available = product.is_active and product.stock > 0 and _variant_is_valid(product, size, color)
        items.append({
            'key': key,
            'product': product,
            'size': size,
            'color': color,
            'quantity': quantity,
            'line_total': product.price * quantity,
            'available': available,
        })
        cleaned_cart[key] = quantity
        product_totals[product_id] = product_totals.get(product_id, 0) + quantity

    for item in items:
        if product_totals[item['product'].pk] > item['product'].stock:
            item['available'] = False

    if cleaned_cart != stored_cart:
        request.session['store_cart'] = cleaned_cart
    return items


def home(request):
    products = Product.objects.filter(is_active=True).select_related('category').prefetch_related('images', 'colors', 'sizes')
    categories = Category.objects.filter(is_active=True).order_by('name')
    collection_icons = {
        'accessories': 'fa-gem',
        'belts': 'fa-grip-lines',
        'hoodies': 'fa-shirt',
        'jackets': 'fa-user-tie',
        'jeans': 'fa-person',
        'pants': 'fa-person',
        'polo-shirts': 'fa-shirt',
        'shirts': 'fa-shirt',
        'shoes': 'fa-shoe-prints',
        'shorts': 'fa-person',
        'sneakers': 'fa-shoe-prints',
        'suits': 'fa-user-tie',
        'sweatshirts': 'fa-shirt',
        't-shirts': 'fa-shirt',
        'trousers': 'fa-person',
        'watches': 'fa-clock',
    }
    collection_default_images = {
        'accessories': 'collections/accessories.jpg',
        'belts': 'collections/belts.jpg',
        'hoodies': 'collections/hoodies.jpg',
        'jackets': 'collections/jackets.jpg',
        'jeans': 'collections/jeans.jpg',
        'pants': 'collections/pants.jpg',
        'polo-shirts': 'collections/polo-shirts.jpg',
        'shirts': 'collections/shirts.jpg',
        'shoes': 'collections/shoes.jpg',
        'shorts': 'collections/shorts.jpg',
        'sneakers': 'collections/sneakers.jpg',
        'suits': 'collections/suits.jpg',
        'sweatshirts': 'collections/sweatshirts.jpg',
        't-shirts': 'collections/t-shirts.jpg',
        'trousers': 'collections/trousers.jpg',
        'watches': 'collections/watches.jpg',
    }
    for category in categories:
        category.collection_image = category.image
        category.default_collection_image = collection_default_images.get(category.slug, '')
        category.collection_icon = collection_icons.get(category.slug, 'fa-shirt')
    context = {
        'categories': categories,
        'new_arrivals': products.order_by('-created_at')[:8],
        'featured_products': products.filter(is_featured=True).order_by('-created_at')[:4],
        'best_sellers': products.filter(order_items__isnull=False).annotate(
            units_sold=Sum('order_items__quantity')
        ).order_by('-units_sold', '-created_at')[:4],
    }
    return render(request, 'home.html', context)


def shop(request):
    search_query = request.GET.get('q', '').strip()
    category_slug = request.GET.get('category', '').strip()
    size_filter = request.GET.get('size', '').strip()
    color_filter = request.GET.get('color', '').strip()
    availability = request.GET.get('availability', '').strip()
    min_price = request.GET.get('min_price', '').strip()
    max_price = request.GET.get('max_price', '').strip()
    sort = request.GET.get('sort', 'newest')
    filter_error = ''
    products = Product.objects.filter(is_active=True).select_related('category').prefetch_related('images', 'colors', 'sizes')

    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(category__name__icontains=search_query)
        )
    if category_slug:
        products = products.filter(category__slug=category_slug, category__is_active=True)
    if size_filter:
        products = products.filter(sizes__size=size_filter)
    if color_filter:
        products = products.filter(colors__color_name=color_filter)
    if availability == 'available':
        products = products.filter(stock__gt=0)
    elif availability == 'sold-out':
        products = products.filter(stock=0)
    if min_price:
        try:
            min_price_value = Decimal(min_price)
        except InvalidOperation:
            filter_error = 'Enter a valid minimum price.'
        else:
            if min_price_value.is_finite() and min_price_value >= 0:
                products = products.filter(price__gte=min_price_value)
            else:
                filter_error = 'Enter a valid minimum price.'
    if max_price:
        try:
            max_price_value = Decimal(max_price)
        except InvalidOperation:
            filter_error = 'Enter a valid maximum price.'
        else:
            if max_price_value.is_finite() and max_price_value >= 0:
                products = products.filter(price__lte=max_price_value)
            else:
                filter_error = 'Enter a valid maximum price.'

    sort_options = {
        'newest': ('-created_at',),
        'price-low': ('price',),
        'price-high': ('-price',),
        'popular': ('-order_items__quantity', '-created_at'),
    }
    if sort == 'popular':
        products = products.annotate(units_sold=Sum('order_items__quantity'))
        products = products.order_by('-units_sold', '-created_at')
    else:
        products = products.order_by(*sort_options.get(sort, sort_options['newest']))

    products = products.distinct()
    page_obj = Paginator(products, 12).get_page(request.GET.get('page'))
    filter_query = request.GET.copy()
    filter_query.pop('page', None)
    context = {
        'page_obj': page_obj,
        'products': page_obj.object_list,
        'categories': Category.objects.filter(is_active=True).order_by('name'),
        'selected_category': Category.objects.filter(slug=category_slug, is_active=True).first() if category_slug else None,
        'search_query': search_query,
        'selected_size': size_filter,
        'selected_color': color_filter,
        'selected_sort': sort,
        'selected_availability': availability,
        'min_price': min_price,
        'max_price': max_price,
        'filter_error': filter_error,
        'filter_query': filter_query.urlencode(),
        'available_sizes': ProductSize.objects.filter(product__is_active=True).values_list('size', flat=True).distinct().order_by('size'),
        'available_colors': ProductColor.objects.filter(product__is_active=True).values_list('color_name', flat=True).distinct().order_by('color_name'),
    }
    return render(request, 'shop.html', context)


def product_detail(request, slug):
    product = get_object_or_404(
        Product.objects.filter(is_active=True).select_related('category').prefetch_related('images', 'colors', 'sizes'),
        slug=slug,
    )
    related_products = Product.objects.filter(
        is_active=True,
        category=product.category,
    ).exclude(pk=product.pk).prefetch_related('images')[:4]
    existing_review = ProductReview.objects.filter(
        user=request.user,
        product=product,
    ).first() if request.user.is_authenticated else None
    context = {
        'product': product,
        'related_products': related_products,
        'is_wishlisted': request.user.is_authenticated and Wishlist.objects.filter(user=request.user, product=product).exists(),
        'reviews': product.reviews.filter(is_approved=True).select_related('user'),
        'review_summary': product.reviews.filter(is_approved=True).aggregate(
            average=Avg('rating'),
            count=Count('id'),
        ),
        'can_review': request.user.is_authenticated and OrderItem.objects.filter(
            order__user=request.user,
            order__status=Order.Status.DELIVERED,
            product=product,
        ).exists(),
        'existing_review': existing_review,
        'review_form': ProductReviewForm(instance=existing_review),
    }
    return render(request, 'product_detail.html', context)


@login_required
@require_POST
def submit_product_review(request, slug):
    product = get_object_or_404(Product, slug=slug, is_active=True)
    has_delivered_order = OrderItem.objects.filter(
        order__user=request.user,
        order__status=Order.Status.DELIVERED,
        product=product,
    ).exists()
    if not has_delivered_order:
        messages.error(request, 'A review is available after this product has been delivered to you.')
        return redirect(f"{reverse('product_detail', args=[product.slug])}#reviews")

    form = ProductReviewForm(request.POST)
    if form.is_valid():
        ProductReview.objects.update_or_create(
            user=request.user,
            product=product,
            defaults={
                'rating': form.cleaned_data['rating'],
                'title': form.cleaned_data['title'],
                'comment': form.cleaned_data['comment'],
                'is_approved': False,
            },
        )
        messages.success(request, 'Thank you. Your review has been sent for approval.')
    else:
        for error_list in form.errors.values():
            for error in error_list:
                messages.error(request, error)
    return redirect(f"{reverse('product_detail', args=[product.slug])}#reviews")


@require_POST
def add_to_cart(request):
    try:
        product_id = int(request.POST.get('product_id', ''))
    except (ValueError, TypeError):
        messages.error(request, 'Choose a valid product.')
        return redirect('shop')
    product = get_object_or_404(Product, pk=product_id, is_active=True)
    size = request.POST.get('size', '').strip()
    color = request.POST.get('color', '').strip()
    try:
        quantity = int(request.POST.get('quantity', '1'))
    except (ValueError, TypeError):
        messages.error(request, 'Choose a valid quantity.')
        return redirect('product_detail', slug=product.slug)

    if product.stock < 1:
        messages.error(request, 'This product is currently out of stock.')
    elif not _variant_is_valid(product, size, color):
        messages.error(request, 'Please choose an available size and color.')
    elif quantity < 1 or quantity > product.stock:
        messages.error(request, 'The requested quantity is not available.')
    else:
        cart = request.session.get('store_cart', {})
        if not isinstance(cart, dict):
            cart = {}
        key = _cart_key(product.pk, size, color)
        current_quantity = cart.get(key, 0)
        try:
            current_quantity = int(current_quantity)
        except (ValueError, TypeError):
            current_quantity = 0
        other_variant_quantity = 0
        for existing_key, existing_quantity in cart.items():
            decoded = _decode_cart_key(existing_key)
            if decoded and decoded[0] == product.pk and existing_key != key:
                try:
                    other_variant_quantity += int(existing_quantity)
                except (ValueError, TypeError):
                    continue
        if other_variant_quantity + current_quantity + quantity > product.stock:
            messages.error(request, 'Your bag already contains the maximum available quantity.')
        else:
            cart[key] = current_quantity + quantity
            request.session['store_cart'] = cart
            messages.success(request, f'{product.name} was added to your bag.')

    return _safe_redirect(request, request.POST.get('next'), 'cart')


@require_POST
def update_cart_item(request):
    key = request.POST.get('key', '')
    decoded = _decode_cart_key(key)
    if decoded is None:
        messages.error(request, 'That bag item could not be updated.')
        return redirect('cart')
    try:
        quantity = int(request.POST.get('quantity', '1'))
    except (ValueError, TypeError):
        messages.error(request, 'Choose a valid quantity.')
        return redirect('cart')

    cart = request.session.get('store_cart', {})
    if not isinstance(cart, dict) or key not in cart:
        messages.error(request, 'That item is no longer in your bag.')
        return redirect('cart')
    product = Product.objects.filter(pk=decoded[0], is_active=True).first()
    other_variant_quantity = 0
    for existing_key, existing_quantity in cart.items():
        existing_decoded = _decode_cart_key(existing_key)
        if existing_decoded and existing_decoded[0] == decoded[0] and existing_key != key:
            try:
                other_variant_quantity += int(existing_quantity)
            except (ValueError, TypeError):
                continue
    if product is None or quantity < 1 or other_variant_quantity + quantity > product.stock:
        messages.error(request, 'The requested quantity is not available.')
    else:
        cart[key] = quantity
        request.session['store_cart'] = cart
        messages.success(request, 'Your bag was updated.')
    return redirect('cart')


@require_POST
def remove_cart_item(request):
    cart = request.session.get('store_cart', {})
    key = request.POST.get('key', '')
    if isinstance(cart, dict) and key in cart:
        del cart[key]
        request.session['store_cart'] = cart
        messages.success(request, 'The item was removed from your bag.')
    return redirect('cart')


def cart(request):
    items = _get_cart(request)
    subtotal = sum((item['line_total'] for item in items), Decimal('0.00'))
    return render(request, 'cart.html', {'items': items, 'subtotal': subtotal})


@login_required
def checkout(request):
    items = _get_cart(request)
    if not items:
        messages.info(request, 'Your bag is empty.')
        return redirect('shop')
    if any(not item['available'] or item['quantity'] > item['product'].stock for item in items):
        messages.error(request, 'Some items in your bag are unavailable. Review your bag before checking out.')
        return redirect('cart')

    profile, _ = CustomerProfile.objects.get_or_create(user=request.user)
    initial = {
        'full_name': request.user.get_full_name(),
        'email': request.user.email,
        'phone': profile.phone,
        'address': profile.address,
        'city': profile.city,
        'country': profile.country,
    }
    if request.method == 'POST':
        form = CheckoutForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    locked_products = {
                        product.pk: product
                        for product in Product.objects.select_for_update().filter(
                            pk__in=[item['product'].pk for item in items],
                            is_active=True,
                        )
                    }
                    product_totals = {}
                    for item in items:
                        product_totals[item['product'].pk] = product_totals.get(item['product'].pk, 0) + item['quantity']
                    for item in items:
                        product = locked_products.get(item['product'].pk)
                        if product is None or product_totals[product.pk] > product.stock:
                            raise ValueError('One or more products no longer have enough stock.')
                        if not _variant_is_valid(product, item['size'], item['color']):
                            raise ValueError('A selected size or color is no longer available.')

                    subtotal = sum(
                        (locked_products[item['product'].pk].price * item['quantity'] for item in items),
                        Decimal('0.00'),
                    )
                    shipping = Decimal('0.00')
                    order = Order.objects.create(
                        user=request.user,
                        full_name=form.cleaned_data['full_name'],
                        email=form.cleaned_data['email'],
                        phone=form.cleaned_data['phone'],
                        address=form.cleaned_data['address'],
                        city=form.cleaned_data['city'],
                        country=form.cleaned_data['country'],
                        notes=form.cleaned_data['notes'],
                        subtotal=subtotal,
                        shipping=shipping,
                        total=subtotal + shipping,
                    )
                    for item in items:
                        product = locked_products[item['product'].pk]
                        OrderItem.objects.create(
                            order=order,
                            product=product,
                            product_name=product.name,
                            unit_price=product.price,
                            quantity=item['quantity'],
                            selected_size=item['size'],
                            selected_color=item['color'],
                        )
                        product.stock -= item['quantity']
                        product.save(update_fields=['stock'])

                    profile.phone = form.cleaned_data['phone']
                    profile.address = form.cleaned_data['address']
                    profile.city = form.cleaned_data['city']
                    profile.country = form.cleaned_data['country']
                    profile.save(update_fields=['phone', 'address', 'city', 'country'])
                    request.session['store_cart'] = {}
            except ValueError as exc:
                messages.error(request, str(exc))
                return redirect('cart')
            messages.success(request, 'Your order has been placed.')
            return redirect('order_confirmation', order_number=order.order_number)
    else:
        form = CheckoutForm(initial=initial)

    subtotal = sum((item['line_total'] for item in items), Decimal('0.00'))
    return render(request, 'checkout.html', {'form': form, 'items': items, 'subtotal': subtotal, 'shipping': Decimal('0.00'), 'total': subtotal})


@login_required
def order_confirmation(request, order_number):
    order = get_object_or_404(Order.objects.prefetch_related('items'), order_number=order_number, user=request.user)
    message_lines = [
        'Hello VIBE STYLE, I would like to confirm my order.',
        f'Order: {order.order_number}',
        'Items:',
    ]
    for item in order.items.all():
        variant = ' / '.join(value for value in (item.selected_size, item.selected_color) if value)
        item_description = f'- {item.product_name} x {item.quantity}'
        if variant:
            item_description += f' ({variant})'
        message_lines.append(item_description)
    message_lines.extend([
        f'Total: ${order.total:.2f}',
        f'Name: {order.full_name}',
        f'Phone: {order.phone}',
        f'Address: {order.address}, {order.city}, {order.country}',
    ])
    message = '\n'.join(message_lines)
    whatsapp_number = ''.join(
        character for character in settings.WHATSAPP_BUSINESS_NUMBER if character.isdigit()
    )
    whatsapp_path = f'https://wa.me/{whatsapp_number}' if whatsapp_number else 'https://wa.me/'
    whatsapp_url = f'{whatsapp_path}?{urlencode({"text": message})}'
    return render(request, 'order_confirmation.html', {
        'order': order,
        'whatsapp_url': whatsapp_url,
    })


def register(request):
    if request.user.is_authenticated:
        return redirect('account')
    if request.method == 'POST':
        form = SignUpForm(request.POST)
        if form.is_valid():
            user = form.save()
            CustomerProfile.objects.create(user=user)
            login(request, user)
            messages.success(request, 'Your account is ready.')
            return redirect('account')
    else:
        form = SignUpForm()
    return render(request, 'store/register.html', {'form': form})


def customer_logout(request):
    if request.method == 'POST':
        logout(request)
        messages.info(request, 'You have been signed out.')
    return redirect('home')


@login_required
def account(request):
    profile, _ = CustomerProfile.objects.get_or_create(user=request.user)
    orders = request.user.store_orders.prefetch_related('items')[:5]
    wishlist_count = request.user.wishlist_items.count()
    return render(request, 'store/account.html', {
        'profile': profile,
        'orders': orders,
        'wishlist_count': wishlist_count,
    })


@login_required
def edit_profile(request):
    profile, _ = CustomerProfile.objects.get_or_create(user=request.user)
    if request.method == 'POST':
        form = CustomerProfileForm(request.POST, instance=profile, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Your profile has been updated.')
            return redirect('account')
    else:
        form = CustomerProfileForm(instance=profile, user=request.user)
    return render(request, 'store/profile_edit.html', {'form': form})


@login_required
def wishlist(request):
    products = Product.objects.filter(wishlisted_by__user=request.user, is_active=True).select_related('category').prefetch_related('images')
    return render(request, 'store/wishlist.html', {'products': products})


@login_required
@require_POST
def toggle_wishlist(request, slug):
    product = get_object_or_404(Product, slug=slug, is_active=True)
    wishlist_item, created = Wishlist.objects.get_or_create(user=request.user, product=product)
    if not created:
        wishlist_item.delete()
        messages.info(request, f'{product.name} was removed from your wishlist.')
    else:
        messages.success(request, f'{product.name} was added to your wishlist.')
    return _safe_redirect(request, request.POST.get('next'), 'wishlist')


@login_required
def order_history(request):
    orders = request.user.store_orders.prefetch_related('items')
    return render(request, 'store/order_history.html', {'orders': orders})


@require_POST
def newsletter_subscribe(request):
    form = NewsletterForm(request.POST)
    if form.is_valid():
        NewsletterSubscriber.objects.get_or_create(email=form.cleaned_data['email'].lower())
        messages.success(request, 'Thank you for subscribing.')
    else:
        messages.error(request, 'Enter a valid email address to subscribe.')
    return _safe_redirect(request, request.POST.get('next'), 'home')


@login_required
def order_detail(request, order_number):
    order = get_object_or_404(Order.objects.prefetch_related('items'), order_number=order_number, user=request.user)
    return render(request, 'store/order_detail.html', {'order': order})


@staff_member_required
def admin_orders(request):
    orders = Order.objects.select_related('user').prefetch_related('items')
    return render(request, 'admin/orders.html', {'orders': orders, 'statuses': Order.Status.choices})


@staff_member_required
def admin_customers(request):
    User = get_user_model()
    customers = User.objects.filter(is_staff=False, is_superuser=False).annotate(
        order_count=Count('store_orders')
    ).order_by('-date_joined')
    page_obj = Paginator(customers, 25).get_page(request.GET.get('page'))
    return render(request, 'admin/customers.html', {'page_obj': page_obj})


@staff_member_required
@require_POST
def admin_update_order_status(request, order_number):
    order = get_object_or_404(Order, order_number=order_number)
    status = request.POST.get('status', '')
    valid_statuses = {choice[0] for choice in Order.Status.choices}
    if status not in valid_statuses:
        messages.error(request, 'Select a valid order status.')
    elif order.status == Order.Status.CANCELLED and status != Order.Status.CANCELLED:
        messages.error(request, 'A cancelled order cannot be reopened from this screen.')
    elif order.status == Order.Status.DELIVERED and status != Order.Status.DELIVERED:
        messages.error(request, 'A delivered order cannot be moved to another status.')
    else:
        with transaction.atomic():
            order = Order.objects.select_for_update().get(pk=order.pk)
            if status == Order.Status.CANCELLED and order.status != Order.Status.CANCELLED:
                restock = {}
                for item in order.items.select_related('product'):
                    if item.product_id:
                        restock[item.product_id] = restock.get(item.product_id, 0) + item.quantity
                products = Product.objects.select_for_update().filter(pk__in=restock)
                for product in products:
                    product.stock += restock[product.pk]
                    product.save(update_fields=['stock'])
            order.status = status
            order.save(update_fields=['status', 'updated_at'])
        messages.success(request, f'Order {order.order_number} updated.')
    return redirect('admin_orders')
