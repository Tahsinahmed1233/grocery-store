from django.contrib import admin, messages
from django.db.models import ProtectedError
from django.shortcuts import redirect
from django.urls import reverse

from .models import Category, Product


def is_store_admin(user):
    return bool(
        user
        and user.is_authenticated
        and user.is_active
        and (user.is_superuser or getattr(user, 'role', None) == 'admin')
    )


class StoreAdminPermissionMixin:
    def has_module_permission(self, request):
        return is_store_admin(request.user)

    def has_view_permission(self, request, obj=None):
        return is_store_admin(request.user)

    def has_add_permission(self, request):
        return is_store_admin(request.user)

    def has_change_permission(self, request, obj=None):
        return is_store_admin(request.user)

    def has_delete_permission(self, request, obj=None):
        return is_store_admin(request.user)


@admin.register(Category)
class CategoryAdmin(StoreAdminPermissionMixin, admin.ModelAdmin):
    list_display = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}

    def _protected_message(self, category, product_count):
        return (
            f'Cannot delete category "{category.name}" because it still has '
            f'{product_count} product(s). Move or delete those products first.'
        )

    def delete_view(self, request, object_id, extra_context=None):
        obj = self.get_object(request, object_id)
        if obj is not None and obj.products.exists():
            count = obj.products.count()
            self.message_user(request, self._protected_message(obj, count), level=messages.ERROR)
            if request.method == 'POST':
                return redirect(reverse('admin:catalog_category_changelist'))
        try:
            return super().delete_view(request, object_id, extra_context=extra_context)
        except ProtectedError:
            if obj is not None:
                self.message_user(
                    request,
                    self._protected_message(obj, obj.products.count()),
                    level=messages.ERROR,
                )
            return redirect(reverse('admin:catalog_category_changelist'))

    def delete_model(self, request, obj):
        try:
            super().delete_model(request, obj)
        except ProtectedError:
            self.message_user(
                request,
                self._protected_message(obj, obj.products.count()),
                level=messages.ERROR,
            )

    def delete_queryset(self, request, queryset):
        blocked = []
        deletable_ids = []
        for category in queryset:
            count = category.products.count()
            if count:
                blocked.append(self._protected_message(category, count))
            else:
                deletable_ids.append(category.pk)

        if deletable_ids:
            super().delete_queryset(request, queryset.filter(pk__in=deletable_ids))

        for msg in blocked:
            self.message_user(request, msg, level=messages.ERROR)


@admin.register(Product)
class ProductAdmin(StoreAdminPermissionMixin, admin.ModelAdmin):
    list_display = ('name', 'category', 'price', 'stock', 'rating', 'is_active')
    list_filter = ('category', 'is_active')
    list_editable = ('price', 'stock', 'is_active')
    search_fields = ('name',)
