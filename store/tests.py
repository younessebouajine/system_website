from decimal import Decimal
from urllib.parse import parse_qs, urlparse

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Category, Order, OrderItem, Product, ProductColor, ProductReview, ProductSize, Wishlist

User = get_user_model()


class StorefrontTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name='Shirts', slug='shirts')
        self.product = Product.objects.create(
            category=self.category,
            name='Oxford Shirt',
            slug='oxford-shirt',
            description='A considered everyday shirt.',
            price='68.00',
            stock=5,
            is_active=True,
        )
        self.size = ProductSize.objects.create(product=self.product, size='M')
        self.color = ProductColor.objects.create(product=self.product, color_name='Navy', color_code='#112244')
        self.customer = User.objects.create_user(username='customer', password='Strong-pass-829', email='customer@example.com')

    def test_storefront_pages_render(self):
        self.assertEqual(self.client.get(reverse('home')).status_code, 200)
        self.assertEqual(self.client.get(reverse('shop')).status_code, 200)
        self.assertEqual(self.client.get(reverse('product_detail', args=[self.product.slug])).status_code, 200)
        filtered_shop = self.client.get(reverse('shop'), {
            'category': self.category.slug,
            'size': self.size.size,
            'color': self.color.color_name,
            'min_price': '60',
            'max_price': '70',
            'availability': 'available',
        })
        self.assertEqual(filtered_shop.context['page_obj'].paginator.count, 1)
        invalid_filter = self.client.get(reverse('shop'), {'min_price': 'not-a-price'})
        self.assertContains(invalid_filter, 'Enter a valid minimum price.')

    def test_collection_cards_use_stock_photo_unless_category_photo_is_uploaded(self):
        self.product.image = 'products/oxford-shirt.jpg'
        self.product.save(update_fields=['image'])

        stock_photo_response = self.client.get(reverse('home'))
        stock_photo_category = next(
            category for category in stock_photo_response.context['categories']
            if category.pk == self.category.pk
        )
        self.assertFalse(stock_photo_category.collection_image)
        self.assertEqual(stock_photo_category.default_collection_image, 'collections/shirts.jpg')
        self.assertContains(stock_photo_response, '/static/collections/shirts.jpg')
        self.assertTrue(all(
            category.default_collection_image
            for category in stock_photo_response.context['categories']
        ))

        self.category.image = 'categories/shirts.jpg'
        self.category.save(update_fields=['image'])
        category_photo_response = self.client.get(reverse('home'))
        category_photo = next(
            category for category in category_photo_response.context['categories']
            if category.pk == self.category.pk
        )
        self.assertEqual(category_photo.collection_image.name, 'categories/shirts.jpg')
        self.assertContains(category_photo_response, '/media/categories/shirts.jpg')

    def test_cart_requires_valid_variant_and_respects_stock(self):
        response = self.client.post(reverse('add_to_cart'), {
            'product_id': self.product.pk,
            'size': 'XXL',
            'color': self.color.color_name,
            'quantity': 1,
            'next': reverse('product_detail', args=[self.product.slug]),
        })
        self.assertRedirects(response, reverse('product_detail', args=[self.product.slug]))
        self.assertEqual(self.client.session.get('store_cart'), None)

        response = self.client.post(reverse('add_to_cart'), {
            'product_id': self.product.pk,
            'size': self.size.size,
            'color': self.color.color_name,
            'quantity': 6,
            'next': reverse('product_detail', args=[self.product.slug]),
        })
        self.assertRedirects(response, reverse('product_detail', args=[self.product.slug]))
        self.assertFalse(self.client.session.get('store_cart', {}))

        self.client.post(reverse('add_to_cart'), {
            'product_id': self.product.pk,
            'size': self.size.size,
            'color': self.color.color_name,
            'quantity': 2,
        })
        response = self.client.get(reverse('cart'))
        self.assertContains(response, '2 item')
        self.assertEqual(response.context['subtotal'], Decimal('136.00'))

    @override_settings(WHATSAPP_BUSINESS_NUMBER='+212 600-123456')
    def test_checkout_creates_private_order_and_decrements_inventory(self):
        self.client.force_login(self.customer)
        self.client.post(reverse('add_to_cart'), {
            'product_id': self.product.pk,
            'size': self.size.size,
            'color': self.color.color_name,
            'quantity': 2,
        })
        response = self.client.post(reverse('checkout'), {
            'full_name': 'Test Customer',
            'email': 'customer@example.com',
            'phone': '555-0101',
            'address': '1 Example Street',
            'city': 'Example City',
            'country': 'Example Country',
            'notes': '',
        })

        order = Order.objects.get(user=self.customer)
        self.assertRedirects(response, reverse('order_confirmation', args=[order.order_number]))
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 3)
        self.assertEqual(OrderItem.objects.filter(order=order).count(), 1)
        self.assertEqual(self.client.session.get('store_cart'), {})
        confirmation = self.client.get(reverse('order_confirmation', args=[order.order_number]))
        self.assertContains(confirmation, 'Confirm on WhatsApp')
        whatsapp_url = confirmation.context['whatsapp_url']
        self.assertTrue(whatsapp_url.startswith('https://wa.me/212600123456?'))
        message = parse_qs(urlparse(whatsapp_url).query)['text'][0]
        self.assertIn(order.order_number, message)
        self.assertIn('Oxford Shirt x 2 (M / Navy)', message)
        self.assertIn('1 Example Street, Example City, Example Country', message)
        self.assertEqual(self.client.get(reverse('order_detail', args=[order.order_number])).status_code, 200)

    @override_settings(WHATSAPP_BUSINESS_NUMBER='')
    def test_whatsapp_confirmation_can_open_contact_picker_without_business_number(self):
        self.client.force_login(self.customer)
        order = Order.objects.create(
            user=self.customer,
            full_name='Test Customer',
            email='customer@example.com',
            phone='555-0101',
            address='1 Example Street',
            city='Example City',
            country='Example Country',
            subtotal='68.00',
            total='68.00',
        )
        OrderItem.objects.create(
            order=order,
            product=self.product,
            product_name=self.product.name,
            unit_price=self.product.price,
            quantity=1,
        )

        response = self.client.get(reverse('order_confirmation', args=[order.order_number]))

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['whatsapp_url'].startswith('https://wa.me/?text='))

    def test_customer_cannot_view_another_users_order_or_admin_pages(self):
        other_customer = User.objects.create_user(username='other', password='Strong-pass-829')
        order = Order.objects.create(
            user=other_customer,
            full_name='Other Customer',
            email='other@example.com',
            phone='555-0102',
            address='2 Example Street',
            city='Example City',
            country='Example Country',
            subtotal='68.00',
            total='68.00',
        )
        self.client.force_login(self.customer)
        self.assertEqual(self.client.get(reverse('order_detail', args=[order.order_number])).status_code, 404)
        self.assertEqual(self.client.get(reverse('admin_orders')).status_code, 302)
        self.assertEqual(self.client.get(reverse('admin_customers')).status_code, 302)

    def test_staff_can_confirm_product_deletion_and_keep_order_snapshot(self):
        staff_user = User.objects.create_user(
            username='product-manager',
            password='Strong-pass-829',
            is_staff=True,
        )
        order = Order.objects.create(
            user=self.customer,
            full_name='Test Customer',
            email='customer@example.com',
            phone='555-0101',
            address='1 Example Street',
            city='Example City',
            country='Example Country',
            subtotal='68.00',
            total='68.00',
        )
        order_item = OrderItem.objects.create(
            order=order,
            product=self.product,
            product_name=self.product.name,
            unit_price=self.product.price,
            quantity=1,
        )
        self.client.force_login(staff_user)

        confirmation = self.client.get(reverse('admin_product_delete', args=[self.product.slug]))

        self.assertEqual(confirmation.status_code, 200)
        self.assertContains(confirmation, self.product.name)
        response = self.client.post(reverse('admin_product_delete', args=[self.product.slug]))
        self.assertRedirects(response, reverse('admin_products'))
        self.assertFalse(Product.objects.filter(pk=self.product.pk).exists())
        order_item.refresh_from_db()
        self.assertIsNone(order_item.product_id)
        self.assertEqual(order_item.product_name, 'Oxford Shirt')

    def test_registration_and_account_pages_render(self):
        response = self.client.post(reverse('register'), {
            'first_name': 'New',
            'last_name': 'Customer',
            'username': 'new-customer',
            'email': 'new@example.com',
            'password1': 'V7!rT9#pQ2zX4@bC',
            'password2': 'V7!rT9#pQ2zX4@bC',
        })
        self.assertRedirects(response, reverse('account'))
        self.assertEqual(self.client.get(reverse('account')).status_code, 200)
        self.assertEqual(self.client.get(reverse('profile_edit')).status_code, 200)
        self.assertEqual(self.client.get(reverse('password_change')).status_code, 200)
        self.client.post(reverse('logout'))
        self.assertEqual(self.client.get(reverse('login')).status_code, 200)
        self.assertEqual(self.client.get(reverse('password_reset')).status_code, 200)

    def test_wishlist_is_owned_by_logged_in_customer(self):
        self.client.force_login(self.customer)
        response = self.client.post(reverse('toggle_wishlist', args=[self.product.slug]))
        self.assertEqual(response.status_code, 302)
        self.assertTrue(Wishlist.objects.filter(user=self.customer, product=self.product).exists())
        self.assertContains(self.client.get(reverse('wishlist')), self.product.name)

    def test_only_delivered_customers_can_submit_public_reviews(self):
        self.client.force_login(self.customer)
        review_data = {'rating': 5, 'title': 'Excellent fit', 'comment': 'Comfortable and well made.'}
        response = self.client.post(reverse('submit_product_review', args=[self.product.slug]), review_data)
        self.assertRedirects(response, f"{reverse('product_detail', args=[self.product.slug])}#reviews")
        self.assertFalse(ProductReview.objects.exists())

        order = Order.objects.create(
            user=self.customer,
            full_name='Test Customer',
            email='customer@example.com',
            phone='555-0101',
            address='1 Example Street',
            city='Example City',
            country='Example Country',
            subtotal='68.00',
            total='68.00',
            status=Order.Status.DELIVERED,
        )
        OrderItem.objects.create(
            order=order,
            product=self.product,
            product_name=self.product.name,
            unit_price='68.00',
            quantity=1,
        )
        self.client.post(reverse('submit_product_review', args=[self.product.slug]), review_data)
        review = ProductReview.objects.get(user=self.customer, product=self.product)
        self.assertFalse(review.is_approved)
        response = self.client.get(reverse('product_detail', args=[self.product.slug]))
        self.assertFalse(response.context['reviews'].exists())
        review.is_approved = True
        review.save(update_fields=['is_approved'])
        self.assertContains(
            self.client.get(reverse('product_detail', args=[self.product.slug])),
            'Excellent fit',
        )

    def test_staff_can_manage_orders_and_cancellation_restocks(self):
        staff_user = User.objects.create_user(
            username='store-manager',
            password='Strong-pass-829',
            is_staff=True,
        )
        order = Order.objects.create(
            user=self.customer,
            full_name='Test Customer',
            email='customer@example.com',
            phone='555-0101',
            address='1 Example Street',
            city='Example City',
            country='Example Country',
            subtotal='68.00',
            total='68.00',
        )
        OrderItem.objects.create(
            order=order,
            product=self.product,
            product_name=self.product.name,
            unit_price='68.00',
            quantity=2,
            selected_size=self.size.size,
            selected_color=self.color.color_name,
        )
        self.client.force_login(staff_user)
        self.assertEqual(self.client.get(reverse('admin_orders')).status_code, 200)
        self.assertEqual(self.client.get(reverse('admin_customers')).status_code, 200)
        self.assertEqual(self.client.get(reverse('admin_dashboard')).status_code, 200)
        self.assertEqual(self.client.get(reverse('admin_products')).status_code, 200)
        self.assertEqual(self.client.get(reverse('admin_categories')).status_code, 200)
        response = self.client.post(
            reverse('admin_update_order_status', args=[order.order_number]),
            {'status': Order.Status.CANCELLED},
        )
        self.assertRedirects(response, reverse('admin_orders'))
        order.refresh_from_db()
        self.product.refresh_from_db()
        self.assertEqual(order.status, Order.Status.CANCELLED)
        self.assertEqual(self.product.stock, 7)
