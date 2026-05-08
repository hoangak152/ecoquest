from django.contrib import admin

from .models import UserProfile, PlayerData, TrashItem, Inventory, Trash
from .utils import normalize_ip
from trash_config.models import LocalityIPRule, ApprovalStatus


admin.site.site_header = "QUẢN TRỊ HỆ THỐNG NÔNG TRẠI"
admin.site.site_title = "Admin NongTrai"
admin.site.index_title = "Bảng điều khiển"


def sync_locality_ip_rule(profile):
    """
    Khi tài khoản được duyệt làm quản trị địa phương:
    - Duyệt locality nếu chưa duyệt
    - Bật locality nếu chưa active
    - Tạo IP rule: register_ip -> locality
    """

    locality = getattr(profile, "locality", None)

    if not locality:
        return

    changed_fields = []

    if locality.approval_status != ApprovalStatus.APPROVED:
        locality.approval_status = ApprovalStatus.APPROVED
        changed_fields.append("approval_status")

    if not locality.is_active:
        locality.is_active = True
        changed_fields.append("is_active")

    if changed_fields:
        locality.save(update_fields=changed_fields)

    ip_prefix = normalize_ip(getattr(profile, "register_ip", ""))

    if not ip_prefix:
        return

    LocalityIPRule.objects.get_or_create(
        locality=locality,
        ip_prefix=ip_prefix,
        defaults={
            "note": "Tự động tạo khi duyệt quản trị địa phương",
        },
    )

    UserProfile.objects.filter(
        register_ip=ip_prefix,
        locality__isnull=True,
    ).update(locality=locality)


@admin.action(description="Duyệt tài khoản quản trị địa phương")
def approve_local_admin(modeladmin, request, queryset):
    for profile in queryset.select_related("user", "locality"):
        profile.is_local_admin = True
        profile.admin_approved = True

        # Không cho tài khoản địa phương vào Django admin
        profile.user.is_staff = False
        profile.user.save(update_fields=["is_staff"])

        profile.save(update_fields=["is_local_admin", "admin_approved"])

        sync_locality_ip_rule(profile)


@admin.action(description="Hủy quyền quản trị địa phương")
def remove_local_admin(modeladmin, request, queryset):
    for profile in queryset.select_related("user"):
        profile.is_local_admin = False
        profile.admin_approved = False

        profile.user.is_staff = False
        profile.user.save(update_fields=["is_staff"])

        profile.save(update_fields=["is_local_admin", "admin_approved"])


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "wants_local_admin",
        "is_local_admin",
        "admin_approved",
        "register_ip",
        "locality",
    )

    list_filter = (
        "wants_local_admin",
        "is_local_admin",
        "admin_approved",
        "locality",
    )

    search_fields = (
        "user__username",
        "user__email",
        "register_ip",
    )

    actions = [
        approve_local_admin,
        remove_local_admin,
    ]

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)

        if obj.is_local_admin and obj.admin_approved:
            sync_locality_ip_rule(obj)


admin.site.register(PlayerData)
admin.site.register(TrashItem)
admin.site.register(Inventory)
admin.site.register(Trash)