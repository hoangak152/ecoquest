from django.contrib import admin
from django.utils.html import format_html
from .models import (
    Locality,
    LocalityIPRule,
    LocalityBin,
    TrashAsset,
    ApprovalStatus,
    BinTemplate,
    TrashTemplate,
)


@admin.action(description="Duyệt dữ liệu")
def approve_items(modeladmin, request, queryset):
    queryset.update(
        approval_status=ApprovalStatus.APPROVED,
        is_active=True
    )


@admin.action(description="Từ chối dữ liệu")
def reject_items(modeladmin, request, queryset):
    queryset.update(
        approval_status=ApprovalStatus.REJECTED,
        is_active=False
    )


class LocalityIPRuleInline(admin.TabularInline):
    model = LocalityIPRule
    extra = 1


@admin.register(Locality)
class LocalityAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "created_by",
        "approval_status",
        "is_active",
    )

    list_filter = (
        "approval_status",
        "is_active",
    )

    search_fields = (
        "name",
        "created_by__username",
    )

    inlines = [LocalityIPRuleInline]
    actions = [approve_items, reject_items]


@admin.register(LocalityBin)
class LocalityBinAdmin(admin.ModelAdmin):
    list_display = (
        "image_preview",
        "label_vi",
        "locality",
        "trash_type",
        "collection_day_labels",
        "created_by",
        "approval_status",
        "is_active",
    )

    list_filter = (
        "locality",
        "trash_type",
        "collection_days",
        "approval_status",
        "is_active",
    )

    search_fields = (
        "label_vi",
        "label_en",
        "locality__name",
    )

    actions = [approve_items, reject_items]

    def image_preview(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" width="70" height="70" style="object-fit:contain;" />',
                obj.image.url
            )
        return "-"

    image_preview.short_description = "Ảnh"


@admin.register(TrashAsset)
class TrashAssetAdmin(admin.ModelAdmin):
    list_display = (
        "image_preview",
        "name_vi",
        "locality",
        "trash_type",
        "level",
        "created_by",
        "approval_status",
        "is_active",
    )

    list_filter = (
        "locality",
        "trash_type",
        "level",
        "approval_status",
        "is_active",
    )

    search_fields = (
        "name_vi",
        "name_en",
        "locality__name",
    )

    actions = [approve_items, reject_items]

    def image_preview(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" width="70" height="70" style="object-fit:contain;" />',
                obj.image.url
            )
        return "-"

    image_preview.short_description = "Ảnh"


@admin.register(BinTemplate)
class BinTemplateAdmin(admin.ModelAdmin):
    list_display = (
        "image_preview",
        "label_vi",
        "trash_type",
        "is_active",
    )

    list_filter = (
        "trash_type",
        "is_active",
    )

    search_fields = (
        "label_vi",
        "label_en",
    )

    def image_preview(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" width="70" height="70" style="object-fit:contain;" />',
                obj.image.url
            )
        return "-"

    image_preview.short_description = "Ảnh"


@admin.register(TrashTemplate)
class TrashTemplateAdmin(admin.ModelAdmin):
    list_display = (
        "image_preview",
        "name_vi",
        "name_en",
        "is_active",
    )

    list_filter = (
        "is_active",
    )

    search_fields = (
        "name_vi",
        "name_en",
    )

    def image_preview(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" width="70" height="70" style="object-fit:contain;" />',
                obj.image.url
            )
        return "-"

    image_preview.short_description = "Ảnh"