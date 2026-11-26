from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import (
    AuthenticationForm,
    PasswordChangeForm,
    PasswordResetForm,
    SetPasswordForm,
    UserCreationForm,
)

from .models import (
    Category,
    CustomerProfile,
    Product,
    ProductColor,
    ProductImage,
    ProductReview,
    ProductSize,
)

User = get_user_model()
FIELD_CLASS = 'mt-1 w-full rounded-xl border border-stone-300 bg-white px-4 py-3 text-sm text-stone-900 outline-none transition focus:border-stone-700 focus:ring-2 focus:ring-stone-200'


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name', 'slug', 'description', 'image', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={'class': FIELD_CLASS}),
            'slug': forms.TextInput(attrs={'class': FIELD_CLASS}),
            'description': forms.Textarea(attrs={'class': FIELD_CLASS, 'rows': 4}),
            'image': forms.ClearableFileInput(attrs={'class': FIELD_CLASS}),
            'is_active': forms.CheckboxInput(attrs={'class': 'h-4 w-4 rounded border-stone-300 text-stone-900 focus:ring-stone-700'}),
        }


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = [
            'category', 'name', 'slug', 'description', 'price', 'compare_price',
            'stock', 'image', 'is_featured', 'is_active',
        ]
        widgets = {
            'category': forms.Select(attrs={'class': FIELD_CLASS}),
            'name': forms.TextInput(attrs={'class': FIELD_CLASS}),
            'slug': forms.TextInput(attrs={'class': FIELD_CLASS}),
            'description': forms.Textarea(attrs={'class': FIELD_CLASS, 'rows': 5}),
            'price': forms.NumberInput(attrs={'class': FIELD_CLASS, 'step': '0.01', 'min': '0'}),
            'compare_price': forms.NumberInput(attrs={'class': FIELD_CLASS, 'step': '0.01', 'min': '0'}),
            'stock': forms.NumberInput(attrs={'class': FIELD_CLASS, 'min': '0'}),
            'image': forms.ClearableFileInput(attrs={'class': FIELD_CLASS}),
            'is_featured': forms.CheckboxInput(attrs={'class': 'h-4 w-4 rounded border-stone-300 text-stone-900 focus:ring-stone-700'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'h-4 w-4 rounded border-stone-300 text-stone-900 focus:ring-stone-700'}),
        }

    def clean_price(self):
        price = self.cleaned_data['price']
        if price < 0:
            raise forms.ValidationError('Price cannot be negative.')
        return price

    def clean_compare_price(self):
        compare_price = self.cleaned_data.get('compare_price')
        price = self.cleaned_data.get('price')
        if compare_price is not None and price is not None and compare_price <= price:
            raise forms.ValidationError('The comparison price must be greater than the selling price.')
        return compare_price


class ProductColorForm(forms.ModelForm):
    class Meta:
        model = ProductColor
        fields = ['color_name', 'color_code']
        widgets = {
            'color_name': forms.TextInput(attrs={'class': FIELD_CLASS, 'placeholder': 'e.g., Black, Navy'}),
            'color_code': forms.TextInput(attrs={'class': FIELD_CLASS, 'type': 'color'}),
        }


class ProductSizeForm(forms.ModelForm):
    class Meta:
        model = ProductSize
        fields = ['size']
        widgets = {
            'size': forms.TextInput(attrs={'class': FIELD_CLASS, 'placeholder': 'e.g., S, M, L, XL'}),
        }


class ProductImageForm(forms.ModelForm):
    class Meta:
        model = ProductImage
        fields = ['image', 'alt_text', 'order']
        widgets = {
            'image': forms.ClearableFileInput(attrs={'class': FIELD_CLASS}),
            'alt_text': forms.TextInput(attrs={'class': FIELD_CLASS, 'placeholder': 'Description of the image'}),
            'order': forms.NumberInput(attrs={'class': FIELD_CLASS, 'min': '0'}),
        }


class SignUpForm(UserCreationForm):
    email = forms.EmailField(widget=forms.EmailInput(attrs={'class': FIELD_CLASS, 'autocomplete': 'email'}))
    first_name = forms.CharField(max_length=150, widget=forms.TextInput(attrs={'class': FIELD_CLASS, 'autocomplete': 'given-name'}))
    last_name = forms.CharField(max_length=150, widget=forms.TextInput(attrs={'class': FIELD_CLASS, 'autocomplete': 'family-name'}))
    username = forms.CharField(max_length=150, widget=forms.TextInput(attrs={'class': FIELD_CLASS, 'autocomplete': 'username'}))

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ('first_name', 'last_name', 'username', 'email')

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account already uses this email address.')
        return email


class CustomerProfileForm(forms.ModelForm):
    first_name = forms.CharField(max_length=150, widget=forms.TextInput(attrs={'class': FIELD_CLASS}))
    last_name = forms.CharField(max_length=150, widget=forms.TextInput(attrs={'class': FIELD_CLASS}))
    email = forms.EmailField(widget=forms.EmailInput(attrs={'class': FIELD_CLASS}))

    class Meta:
        model = CustomerProfile
        fields = ['phone', 'address', 'city', 'country']
        widgets = {
            'phone': forms.TextInput(attrs={'class': FIELD_CLASS, 'autocomplete': 'tel'}),
            'address': forms.TextInput(attrs={'class': FIELD_CLASS, 'autocomplete': 'street-address'}),
            'city': forms.TextInput(attrs={'class': FIELD_CLASS, 'autocomplete': 'address-level2'}),
            'country': forms.TextInput(attrs={'class': FIELD_CLASS, 'autocomplete': 'country-name'}),
        }

    def __init__(self, *args, user=None, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)
        if user is not None:
            self.fields['first_name'].initial = user.first_name
            self.fields['last_name'].initial = user.last_name
            self.fields['email'].initial = user.email

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        existing_users = User.objects.filter(email__iexact=email)
        if self.user is not None:
            existing_users = existing_users.exclude(pk=self.user.pk)
        if existing_users.exists():
            raise forms.ValidationError('Another account already uses this email address.')
        return email

    def save(self, commit=True):
        profile = super().save(commit=False)
        if self.user is not None:
            self.user.first_name = self.cleaned_data['first_name']
            self.user.last_name = self.cleaned_data['last_name']
            self.user.email = self.cleaned_data['email']
            if commit:
                self.user.save(update_fields=['first_name', 'last_name', 'email'])
                profile.save()
        elif commit:
            profile.save()
        return profile


class CheckoutForm(forms.Form):
    full_name = forms.CharField(max_length=150, widget=forms.TextInput(attrs={'class': FIELD_CLASS, 'autocomplete': 'name'}))
    email = forms.EmailField(widget=forms.EmailInput(attrs={'class': FIELD_CLASS, 'autocomplete': 'email'}))
    phone = forms.CharField(max_length=30, widget=forms.TextInput(attrs={'class': FIELD_CLASS, 'autocomplete': 'tel'}))
    address = forms.CharField(max_length=255, widget=forms.TextInput(attrs={'class': FIELD_CLASS, 'autocomplete': 'street-address'}))
    city = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'class': FIELD_CLASS, 'autocomplete': 'address-level2'}))
    country = forms.CharField(max_length=100, widget=forms.TextInput(attrs={'class': FIELD_CLASS, 'autocomplete': 'country-name'}))
    notes = forms.CharField(required=False, widget=forms.Textarea(attrs={'class': FIELD_CLASS, 'rows': 3}))


class NewsletterForm(forms.Form):
    email = forms.EmailField(widget=forms.EmailInput(attrs={
        'class': 'min-w-0 flex-1 bg-transparent px-4 py-3 text-sm text-white placeholder:text-stone-400 focus:outline-none',
        'placeholder': 'Your email address',
        'autocomplete': 'email',
    }))


class CustomerLoginForm(AuthenticationForm):
    username = forms.CharField(widget=forms.TextInput(attrs={'class': FIELD_CLASS, 'autocomplete': 'username'}))
    password = forms.CharField(widget=forms.PasswordInput(attrs={'class': FIELD_CLASS, 'autocomplete': 'current-password'}))


class CustomerPasswordChangeForm(PasswordChangeForm):
    old_password = forms.CharField(widget=forms.PasswordInput(attrs={'class': FIELD_CLASS, 'autocomplete': 'current-password'}))
    new_password1 = forms.CharField(widget=forms.PasswordInput(attrs={'class': FIELD_CLASS, 'autocomplete': 'new-password'}))
    new_password2 = forms.CharField(widget=forms.PasswordInput(attrs={'class': FIELD_CLASS, 'autocomplete': 'new-password'}))


class CustomerPasswordResetForm(PasswordResetForm):
    email = forms.EmailField(widget=forms.EmailInput(attrs={'class': FIELD_CLASS, 'autocomplete': 'email'}))


class CustomerSetPasswordForm(SetPasswordForm):
    new_password1 = forms.CharField(widget=forms.PasswordInput(attrs={'class': FIELD_CLASS, 'autocomplete': 'new-password'}))
    new_password2 = forms.CharField(widget=forms.PasswordInput(attrs={'class': FIELD_CLASS, 'autocomplete': 'new-password'}))


class ProductReviewForm(forms.ModelForm):
    class Meta:
        model = ProductReview
        fields = ['rating', 'title', 'comment']
        widgets = {
            'rating': forms.Select(attrs={'class': FIELD_CLASS}),
            'title': forms.TextInput(attrs={'class': FIELD_CLASS, 'maxlength': 120}),
            'comment': forms.Textarea(attrs={'class': FIELD_CLASS, 'rows': 4}),
        }

    def clean_comment(self):
        comment = self.cleaned_data['comment'].strip()
        if len(comment) < 10:
            raise forms.ValidationError('Please share at least 10 characters about your experience.')
        return comment
