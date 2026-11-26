from django.urls import path
from django.contrib.auth import views as auth_views
from django.urls import reverse_lazy
from .forms import (
    CustomerLoginForm,
    CustomerPasswordChangeForm,
    CustomerPasswordResetForm,
    CustomerSetPasswordForm,
)
from . import views
from . import adminviews

urlpatterns = [
    path('', views.home, name='home'),
    path('shop/', views.shop, name='shop'),
    path('products/<slug:slug>/', views.product_detail, name='product_detail'),
    path('products/<slug:slug>/reviews/', views.submit_product_review, name='submit_product_review'),
    path('cart/', views.cart, name='cart'),
    path('cart/add/', views.add_to_cart, name='add_to_cart'),
    path('cart/update/', views.update_cart_item, name='update_cart_item'),
    path('cart/remove/', views.remove_cart_item, name='remove_cart_item'),
    path('checkout/', views.checkout, name='checkout'),
    path('newsletter/subscribe/', views.newsletter_subscribe, name='newsletter_subscribe'),
    path('account/register/', views.register, name='register'),
    path('account/login/', auth_views.LoginView.as_view(
        template_name='store/login.html',
        form_class=CustomerLoginForm,
        redirect_authenticated_user=True,
    ), name='login'),
    path('account/logout/', views.customer_logout, name='logout'),
    path('account/', views.account, name='account'),
    path('account/profile/', views.edit_profile, name='profile_edit'),
    path('account/wishlist/', views.wishlist, name='wishlist'),
    path('account/wishlist/<slug:slug>/toggle/', views.toggle_wishlist, name='toggle_wishlist'),
    path('account/orders/', views.order_history, name='order_history'),
    path('account/orders/<str:order_number>/', views.order_detail, name='order_detail'),
    path('orders/<str:order_number>/confirmation/', views.order_confirmation, name='order_confirmation'),
    path(
        'account/password-change/',
        auth_views.PasswordChangeView.as_view(
            template_name='store/password_change.html',
            form_class=CustomerPasswordChangeForm,
            success_url=reverse_lazy('account'),
        ),
        name='password_change',
    ),
    path(
        'account/password-reset/',
        auth_views.PasswordResetView.as_view(
            template_name='store/password_reset.html',
            form_class=CustomerPasswordResetForm,
            email_template_name='registration/password_reset_email.html',
            subject_template_name='registration/password_reset_subject.txt',
            success_url=reverse_lazy('password_reset_done'),
        ),
        name='password_reset',
    ),
    path(
        'account/password-reset/done/',
        auth_views.PasswordResetDoneView.as_view(template_name='store/password_reset_done.html'),
        name='password_reset_done',
    ),
    path(
        'account/reset/<uidb64>/<token>/',
        auth_views.PasswordResetConfirmView.as_view(
            template_name='store/password_reset_confirm.html',
            form_class=CustomerSetPasswordForm,
            success_url=reverse_lazy('password_reset_complete'),
        ),
        name='password_reset_confirm',
    ),
    path(
        'account/reset/complete/',
        auth_views.PasswordResetCompleteView.as_view(template_name='store/password_reset_complete.html'),
        name='password_reset_complete',
    ),

    path('admin-dashboard/orders/', views.admin_orders, name='admin_orders'),
    path('admin-dashboard/orders/<str:order_number>/status/', views.admin_update_order_status, name='admin_update_order_status'),
    path('admin-dashboard/customers/', views.admin_customers, name='admin_customers'),
    path('admin-dashboard/', adminviews.admin_dashboard, name='admin_dashboard'),
    path('admin-dashboard/products/', adminviews.admin_products, name='admin_products'),
    path('admin-dashboard/products/create/', adminviews.admin_product_create, name='admin_product_create'),
    path('admin-dashboard/products/<slug:slug>/', adminviews.admin_product_detail, name='admin_product_detail'),
    path('admin-dashboard/products/<slug:slug>/edit/', adminviews.admin_product_edit, name='admin_product_edit'),
    path('admin-dashboard/products/<slug:slug>/delete/', adminviews.admin_product_delete, name='admin_product_delete'),
    
    # Color Management URLs
    path('admin-dashboard/products/<slug:slug>/colors/add/', adminviews.admin_product_color_add, name='admin_product_color_add'),
    path('admin-dashboard/colors/<int:color_id>/edit/', adminviews.admin_product_color_edit, name='admin_product_color_edit'),
    path('admin-dashboard/colors/<int:color_id>/delete/', adminviews.admin_product_color_delete, name='admin_product_color_delete'),
    
    # Size Management URLs
    path('admin-dashboard/products/<slug:slug>/sizes/add/', adminviews.admin_product_size_add, name='admin_product_size_add'),
    path('admin-dashboard/sizes/<int:size_id>/edit/', adminviews.admin_product_size_edit, name='admin_product_size_edit'),
    path('admin-dashboard/sizes/<int:size_id>/delete/', adminviews.admin_product_size_delete, name='admin_product_size_delete'),
    
    # Image Management URLs
    path('admin-dashboard/products/<slug:slug>/images/add/', adminviews.admin_product_image_add, name='admin_product_image_add'),
    path('admin-dashboard/images/<int:image_id>/edit/', adminviews.admin_product_image_edit, name='admin_product_image_edit'),
    path('admin-dashboard/images/<int:image_id>/delete/', adminviews.admin_product_image_delete, name='admin_product_image_delete'),
    
    path('admin-dashboard/categories/', adminviews.admin_categories, name='admin_categories'),
    path('admin-dashboard/categories/create/', adminviews.admin_category_create, name='admin_category_create'),
    path('admin-dashboard/categories/<slug:slug>/', adminviews.admin_category_detail, name='admin_category_detail'),
    path('admin-dashboard/categories/<slug:slug>/edit/', adminviews.admin_category_edit, name='admin_category_edit'),
    path('admin-dashboard/categories/<slug:slug>/delete/', adminviews.admin_category_delete, name='admin_category_delete'),
    
    path('admin-dashboard/bulk-action/', adminviews.admin_bulk_action, name='admin_bulk_action'),
]