from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.core.paginator import Paginator
from django.db.models import Q, Sum
from .models import Category, Order, Product, ProductColor, ProductSize, ProductImage
from .forms import CategoryForm, ProductForm, ProductColorForm, ProductSizeForm, ProductImageForm

@staff_member_required
def admin_dashboard(request):
    User = get_user_model()
    total_products = Product.objects.count()
    total_categories = Category.objects.count()
    active_products = Product.objects.filter(is_active=True).count()
    total_orders = Order.objects.count()
    customer_count = User.objects.filter(is_staff=False, is_superuser=False).count()
    revenue = Order.objects.exclude(status=Order.Status.CANCELLED).aggregate(total=Sum('total'))['total'] or 0
    recent_products = Product.objects.order_by('-created_at')[:5]
    recent_orders = Order.objects.select_related('user').order_by('-created_at')[:5]
    
    context = {
        'total_products': total_products,
        'total_categories': total_categories,
        'active_products': active_products,
        'total_orders': total_orders,
        'customer_count': customer_count,
        'revenue': revenue,
        'recent_products': recent_products,
        'recent_orders': recent_orders,
    }
    return render(request, 'admin/dashboard.html', context)

@staff_member_required
def admin_products(request):
    search_query = request.GET.get('search', '').strip()
    category_id = request.GET.get('category', '').strip()
    status = request.GET.get('status', '').strip()
    products = Product.objects.all().select_related('category')

    if search_query:
        products = products.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(category__name__icontains=search_query)
        )
    if category_id.isdigit():
        products = products.filter(category_id=int(category_id))
    if status == 'active':
        products = products.filter(is_active=True)
    elif status == 'inactive':
        products = products.filter(is_active=False)

    products = products.order_by('-created_at')
    paginator = Paginator(products, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    filter_query = request.GET.copy()
    filter_query.pop('page', None)
    
    return render(request, 'admin/products.html', {
        'page_obj': page_obj,
        'categories': Category.objects.order_by('name'),
        'search_query': search_query,
        'selected_category': category_id,
        'selected_status': status,
        'filter_query': filter_query.urlencode(),
    })

@staff_member_required
def admin_product_create(request):
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save()
            messages.success(request, f'Product "{product.name}" created successfully!')
            return redirect('admin_product_edit', slug=product.slug)
    else:
        form = ProductForm()
    
    return render(request, 'admin/product_form.html', {'form': form, 'action': 'Create'})

@staff_member_required
def admin_product_edit(request, slug):
    product = get_object_or_404(Product, slug=slug)
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            form.save()
            messages.success(request, f'Product "{product.name}" updated successfully!')
            return redirect('admin_product_edit', slug=product.slug)
    else:
        form = ProductForm(instance=product)
    
    colors = product.colors.all()
    sizes = product.sizes.all()
    images = product.images.all()
    
    return render(request, 'admin/product_form.html', {
        'form': form, 
        'action': 'Edit', 
        'product': product,
        'colors': colors,
        'sizes': sizes,
        'images': images,
    })

@staff_member_required
def admin_product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug)
    return render(request, 'admin/product_detail.html', {'product': product})

@staff_member_required
def admin_product_delete(request, slug):
    product = get_object_or_404(Product, slug=slug)
    if request.method == 'POST':
        product_name = product.name
        product.delete()
        messages.success(request, f'Product "{product_name}" deleted successfully!')
        return redirect('admin_products')
    
    return render(request, 'admin/product_confirm_delete.html', {'product': product})

# Color Management
@staff_member_required
def admin_product_color_add(request, slug):
    product = get_object_or_404(Product, slug=slug)
    if request.method == 'POST':
        form = ProductColorForm(request.POST)
        if form.is_valid():
            color = form.save(commit=False)
            color.product = product
            color.save()
            messages.success(request, f'Color "{color.color_name}" added successfully!')
            return redirect('admin_product_edit', slug=product.slug)
    else:
        form = ProductColorForm()
    
    return render(request, 'admin/product_color_form.html', {'form': form, 'product': product, 'action': 'Add'})

@staff_member_required
def admin_product_color_edit(request, color_id):
    color = get_object_or_404(ProductColor, id=color_id)
    if request.method == 'POST':
        form = ProductColorForm(request.POST, instance=color)
        if form.is_valid():
            form.save()
            messages.success(request, f'Color "{color.color_name}" updated successfully!')
            return redirect('admin_product_edit', slug=color.product.slug)
    else:
        form = ProductColorForm(instance=color)
    
    return render(request, 'admin/product_color_form.html', {'form': form, 'product': color.product, 'color': color, 'action': 'Edit'})

@staff_member_required
def admin_product_color_delete(request, color_id):
    color = get_object_or_404(ProductColor, id=color_id)
    product_slug = color.product.slug
    if request.method == 'POST':
        color.delete()
        messages.success(request, 'Color deleted successfully!')
        return redirect('admin_product_edit', slug=product_slug)
    
    return render(request, 'admin/product_color_confirm_delete.html', {'color': color, 'product': color.product})

# Size Management
@staff_member_required
def admin_product_size_add(request, slug):
    product = get_object_or_404(Product, slug=slug)
    if request.method == 'POST':
        form = ProductSizeForm(request.POST)
        if form.is_valid():
            size = form.save(commit=False)
            size.product = product
            size.save()
            messages.success(request, f'Size "{size.size}" added successfully!')
            return redirect('admin_product_edit', slug=product.slug)
    else:
        form = ProductSizeForm()
    
    return render(request, 'admin/product_size_form.html', {'form': form, 'product': product, 'action': 'Add'})

@staff_member_required
def admin_product_size_edit(request, size_id):
    size = get_object_or_404(ProductSize, id=size_id)
    if request.method == 'POST':
        form = ProductSizeForm(request.POST, instance=size)
        if form.is_valid():
            form.save()
            messages.success(request, f'Size "{size.size}" updated successfully!')
            return redirect('admin_product_edit', slug=size.product.slug)
    else:
        form = ProductSizeForm(instance=size)
    
    return render(request, 'admin/product_size_form.html', {'form': form, 'product': size.product, 'size': size, 'action': 'Edit'})

@staff_member_required
def admin_product_size_delete(request, size_id):
    size = get_object_or_404(ProductSize, id=size_id)
    product_slug = size.product.slug
    if request.method == 'POST':
        size.delete()
        messages.success(request, 'Size deleted successfully!')
        return redirect('admin_product_edit', slug=product_slug)
    
    return render(request, 'admin/product_size_confirm_delete.html', {'size': size, 'product': size.product})

# Image Management
@staff_member_required
def admin_product_image_add(request, slug):
    product = get_object_or_404(Product, slug=slug)
    if request.method == 'POST':
        form = ProductImageForm(request.POST, request.FILES)
        if form.is_valid():
            image = form.save(commit=False)
            image.product = product
            image.save()
            messages.success(request, 'Image added successfully!')
            return redirect('admin_product_edit', slug=product.slug)
    else:
        form = ProductImageForm()
    
    return render(request, 'admin/product_image_form.html', {'form': form, 'product': product, 'action': 'Add'})

@staff_member_required
def admin_product_image_edit(request, image_id):
    image = get_object_or_404(ProductImage, id=image_id)
    if request.method == 'POST':
        form = ProductImageForm(request.POST, request.FILES, instance=image)
        if form.is_valid():
            form.save()
            messages.success(request, 'Image updated successfully!')
            return redirect('admin_product_edit', slug=image.product.slug)
    else:
        form = ProductImageForm(instance=image)
    
    return render(request, 'admin/product_image_form.html', {'form': form, 'product': image.product, 'image': image, 'action': 'Edit'})

@staff_member_required
def admin_product_image_delete(request, image_id):
    image = get_object_or_404(ProductImage, id=image_id)
    product_slug = image.product.slug
    if request.method == 'POST':
        image.delete()
        messages.success(request, 'Image deleted successfully!')
        return redirect('admin_product_edit', slug=product_slug)
    
    return render(request, 'admin/product_image_confirm_delete.html', {'image': image, 'product': image.product})

@staff_member_required
def admin_categories(request):
    categories = Category.objects.order_by('name')
    paginator = Paginator(categories, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'admin/categories.html', {'page_obj': page_obj})

@staff_member_required
def admin_category_create(request):
    if request.method == 'POST':
        form = CategoryForm(request.POST, request.FILES)
        if form.is_valid():
            category = form.save()
            messages.success(request, f'Category "{category.name}" created successfully!')
            return redirect('admin_category_detail', slug=category.slug)
    else:
        form = CategoryForm()
    
    return render(request, 'admin/category_form.html', {'form': form, 'action': 'Create'})

@staff_member_required
def admin_category_detail(request, slug):
    category = get_object_or_404(Category, slug=slug)
    products = category.products.filter(is_active=True)
    return render(request, 'admin/category_detail.html', {'category': category, 'products': products})

@staff_member_required
def admin_category_edit(request, slug):
    category = get_object_or_404(Category, slug=slug)
    if request.method == 'POST':
        form = CategoryForm(request.POST, request.FILES, instance=category)
        if form.is_valid():
            form.save()
            messages.success(request, f'Category "{category.name}" updated successfully!')
            return redirect('admin_category_detail', slug=category.slug)
    else:
        form = CategoryForm(instance=category)
    
    return render(request, 'admin/category_form.html', {'form': form, 'action': 'Edit', 'category': category})

@staff_member_required
def admin_category_delete(request, slug):
    category = get_object_or_404(Category, slug=slug)
    if request.method == 'POST':
        category_name = category.name
        category.delete()
        messages.success(request, f'Category "{category_name}" deleted successfully!')
        return redirect('admin_categories')
    
    return render(request, 'admin/category_confirm_delete.html', {'category': category})

@staff_member_required
def admin_bulk_action(request):
    if request.method == 'POST':
        action = request.POST.get('action')
        item_type = request.POST.get('item_type')
        selected_ids = request.POST.getlist('selected_ids')
        
        if not selected_ids:
            messages.error(request, 'No items selected.')
            return redirect(request.META.get('HTTP_REFERER', 'admin_dashboard'))
        
        if item_type == 'product':
            items = Product.objects.filter(id__in=selected_ids)
            if action == 'delete':
                count = items.count()
                items.delete()
                messages.success(request, f'{count} products deleted successfully!')
            elif action == 'activate':
                count = items.update(is_active=True)
                messages.success(request, f'{count} products activated!')
            elif action == 'deactivate':
                count = items.update(is_active=False)
                messages.success(request, f'{count} products deactivated!')
            elif action == 'feature':
                count = items.update(is_featured=True)
                messages.success(request, f'{count} products featured!')
            elif action == 'unfeature':
                count = items.update(is_featured=False)
                messages.success(request, f'{count} products removed from featured!')
            
        
        elif item_type == 'category':
            items = Category.objects.filter(id__in=selected_ids)
            if action == 'delete':
                count = items.count()
                items.delete()
                messages.success(request, f'{count} categories deleted successfully!')
            elif action == 'activate':
                count = items.update(is_active=True)
                messages.success(request, f'{count} categories activated!')
            elif action == 'deactivate':
                count = items.update(is_active=False)
                messages.success(request, f'{count} categories deactivated!')
        
        return redirect(request.META.get('HTTP_REFERER', 'admin_dashboard'))
    
    return redirect('admin_dashboard')