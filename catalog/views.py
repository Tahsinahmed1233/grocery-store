from decimal import Decimal, InvalidOperation

from django.core.paginator import Paginator
from django.db.models import Q
from django.http import QueryDict
from django.shortcuts import get_object_or_404, render

from .models import Category, Product


def _parse_non_negative_decimal(raw_value, max_value=None):
    if raw_value is None:
        return None
    cleaned = raw_value.strip()
    if not cleaned:
        return None
    try:
        value = Decimal(cleaned)
        if not value.is_finite() or value < 0:
            return None
        if max_value is not None and value > max_value:
            return None
        return value
    except (InvalidOperation, ValueError):
        return None


def product_list(request):
    products = Product.objects.select_related('category').filter(is_active=True)
    categories = Category.objects.all()

    q = request.GET.get('q', '').strip()
    category_slug = request.GET.get('category', '').strip()
    min_price_raw = request.GET.get('min_price', '').strip()
    max_price_raw = request.GET.get('max_price', '').strip()
    min_rating_raw = request.GET.get('min_rating', '').strip()

    selected_category = None
    if category_slug:
        selected_category = categories.filter(slug=category_slug).first()

    min_price = _parse_non_negative_decimal(min_price_raw)
    max_price = _parse_non_negative_decimal(max_price_raw)
    min_rating = _parse_non_negative_decimal(min_rating_raw, max_value=Decimal('5'))

    if q:
        products = products.filter(Q(name__icontains=q) | Q(description__icontains=q))
    if selected_category:
        products = products.filter(category=selected_category)
    if min_price is not None:
        products = products.filter(price__gte=min_price)
    if max_price is not None:
        products = products.filter(price__lte=max_price)
    if min_rating is not None:
        products = products.filter(rating__gte=min_rating)

    paginator = Paginator(products, 12)
    page_obj = paginator.get_page(request.GET.get('page'))

    query_params = QueryDict(mutable=True)
    if q:
        query_params['q'] = q
    if selected_category:
        query_params['category'] = selected_category.slug
    if min_price is not None:
        query_params['min_price'] = min_price_raw
    if max_price is not None:
        query_params['max_price'] = max_price_raw
    if min_rating is not None:
        query_params['min_rating'] = min_rating_raw

    context = {
        'page_obj': page_obj,
        'categories': categories,
        'total_results': paginator.count,
        'filter_query_string': query_params.urlencode(),
        'has_active_filters': bool(query_params),
        'filters': {
            'q': q,
            'category': selected_category.slug if selected_category else '',
            'min_price': min_price_raw if min_price is not None else '',
            'max_price': max_price_raw if max_price is not None else '',
            'min_rating': min_rating_raw if min_rating is not None else '',
        },
    }
    return render(request, 'catalog/product_list.html', context)


def product_detail(request, pk):
    product = get_object_or_404(
        Product.objects.select_related('category'),
        pk=pk,
        is_active=True,
    )
    return render(request, 'catalog/product_detail.html', {'product': product})
