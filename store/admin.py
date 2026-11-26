from django.contrib import admin
from . import models

class ProductColorInline(admin.TabularInline):
    model = models.ProductColor
    extra = 1
    fields = ['color_name', 'color_code']

class ProductSizeInline(admin.TabularInline):
    model = models.ProductSize
    extra = 1
    fields = ['size']

class ProductImageInline(admin.TabularInline):
    model = models.ProductImage
    extra = 1
    fields = ['image', 'alt_text', 'order']
    ordering = ['order']

@admin.register(models.Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'is_active']
    list_filter = ['is_active']
    prepopulated_fields = {'slug': ('name',)}

@admin.register(models.Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'price', 'stock', 'is_featured', 'is_active']
    list_filter = ['category', 'is_featured', 'is_active']
    search_fields = ['name', 'description']
    prepopulated_fields = {'slug': ('name',)}
    inlines = [ProductColorInline, ProductSizeInline, ProductImageInline]


@admin.register(models.Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['order_number', 'full_name', 'total', 'status', 'payment_method', 'created_at']
    list_filter = ['status', 'payment_method', 'created_at']
    search_fields = ['order_number', 'full_name', 'email', 'phone']
    readonly_fields = ['order_number', 'user', 'subtotal', 'shipping', 'total', 'created_at', 'updated_at']
    inlines = []


@admin.register(models.OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ['order', 'product_name', 'quantity', 'unit_price']
    search_fields = ['order__order_number', 'product_name']


@admin.register(models.NewsletterSubscriber)
class NewsletterSubscriberAdmin(admin.ModelAdmin):
    list_display = ['email', 'subscribed_at']
    search_fields = ['email']


@admin.register(models.ProductReview)
class ProductReviewAdmin(admin.ModelAdmin):
    list_display = ['product', 'user', 'rating', 'is_approved', 'created_at']
    list_filter = ['rating', 'is_approved', 'created_at']
    search_fields = ['product__name', 'user__username', 'title', 'comment']


admin.site.site_header = 'MENSWEAR Admin'