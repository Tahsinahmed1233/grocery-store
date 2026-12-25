import re
from decimal import Decimal
from urllib.parse import urlencode

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from catalog.models import Product

from .models import Cart, CartItem

_POSITIVE_INT_RE = re.compile(r'^[0-9]+$')


def _parse_positive_int(raw_value):
    if raw_value is None:
        return None
    cleaned = str(raw_value).strip()
    if not _POSITIVE_INT_RE.fullmatch(cleaned):
        return None
    value = int(cleaned)
    if value < 1:
        return None
    return value


def _safe_redirect_url(request, fallback_url):
    next_url = request.POST.get('next', '').strip()
    if next_url and url_has_allowed_host_and_scheme(
        url=next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return next_url
    return fallback_url


@login_required
def cart_detail(request):
    cart = Cart.objects.filter(user=request.user).first()
    rows = []
    cart_total = Decimal('0.00')
    excluded_count = 0

    if cart is not None:
        items = cart.items.select_related('product', 'product__category').order_by('id')
        for item in items:
            product = item.product
            subtotal = product.price * item.quantity
            warning = None
            included = True

            if not product.is_active:
                warning = 'This product is no longer available and is excluded from your total.'
                included = False
            elif product.stock <= 0:
                warning = 'This product is out of stock and is excluded from your total.'
                included = False
            elif item.quantity > product.stock:
                warning = (
                    f'Only {product.stock} left in stock. '
                    'Please update the quantity — excluded from your total.'
                )
                included = False

            if included:
                cart_total += subtotal
            else:
                excluded_count += 1

            rows.append({
                'item': item,
                'subtotal': subtotal,
                'warning': warning,
                'included': included,
            })

    return render(
        request,
        'cart/cart_detail.html',
        {
            'rows': rows,
            'cart_total': cart_total,
            'excluded_count': excluded_count,
        },
    )


@require_POST
def add_to_cart(request, product_id):
    if not request.user.is_authenticated:
        get_object_or_404(Product, pk=product_id, is_active=True)
        product_url = reverse('catalog:product_detail', args=[product_id])
        login_url = f"{reverse('accounts:login')}?{urlencode({'next': product_url})}"
        return redirect(login_url)

    product = get_object_or_404(Product, pk=product_id)
    fallback_url = (
        reverse('catalog:product_detail', args=[product.pk])
        if product.is_active
        else reverse('catalog:product_list')
    )
    redirect_url = _safe_redirect_url(request, fallback_url)

    if not product.is_active:
        messages.error(request, f'"{product.name}" is no longer available and cannot be added.')
        return redirect(reverse('catalog:product_list'))

    if product.stock <= 0:
        messages.error(request, f'"{product.name}" is currently out of stock.')
        return redirect(redirect_url)

    quantity = _parse_positive_int(request.POST.get('quantity'))
    if quantity is None:
        messages.error(request, 'Please enter a valid whole number quantity of at least 1.')
        return redirect(redirect_url)

    with transaction.atomic():
        cart, _ = Cart.objects.get_or_create(user=request.user)
        existing_item = CartItem.objects.select_for_update().filter(
            cart=cart,
            product=product,
        ).first()

        if existing_item is not None:
            new_quantity = existing_item.quantity + quantity
            if new_quantity > product.stock:
                messages.error(
                    request,
                    f'Cannot add {quantity} more of "{product.name}". '
                    f'You already have {existing_item.quantity} in your cart and only {product.stock} are in stock.',
                )
                return redirect(redirect_url)
            existing_item.quantity = new_quantity
            existing_item.save(update_fields=['quantity'])
            messages.success(
                request,
                f'Updated "{product.name}" quantity to {new_quantity} in your cart.',
            )
        else:
            if quantity > product.stock:
                messages.error(
                    request,
                    f'Only {product.stock} of "{product.name}" available in stock.',
                )
                return redirect(redirect_url)
            CartItem.objects.create(cart=cart, product=product, quantity=quantity)
            messages.success(
                request,
                f'Added {quantity} × "{product.name}" to your cart.',
            )

    return redirect(redirect_url)


@login_required
@require_POST
def update_cart_item(request, item_id):
    item = get_object_or_404(
        CartItem.objects.select_related('product'),
        pk=item_id,
        cart__user=request.user,
    )
    product = item.product

    if not product.is_active:
        messages.error(request, f'"{product.name}" is no longer available. Please remove it from your cart.')
        return redirect('cart:detail')

    if product.stock <= 0:
        messages.error(request, f'"{product.name}" is out of stock. Please remove it from your cart.')
        return redirect('cart:detail')

    quantity = _parse_positive_int(request.POST.get('quantity'))
    if quantity is None:
        messages.error(request, 'Quantity must be a whole number of at least 1.')
        return redirect('cart:detail')

    if quantity > product.stock:
        messages.error(
            request,
            f'Only {product.stock} of "{product.name}" available in stock.',
        )
        return redirect('cart:detail')

    item.quantity = quantity
    item.save(update_fields=['quantity'])
    messages.success(request, f'Updated "{product.name}" quantity to {quantity}.')
    return redirect('cart:detail')


@login_required
@require_POST
def remove_cart_item(request, item_id):
    item = get_object_or_404(
        CartItem.objects.select_related('product'),
        pk=item_id,
        cart__user=request.user,
    )
    product_name = item.product.name
    item.delete()
    messages.info(request, f'Removed "{product_name}" from your cart.')
    return redirect('cart:detail')
