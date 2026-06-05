from accounts.utils import normalize_ip
from .models import ApprovalStatus


def get_user_register_ip(request):
    if not request.user.is_authenticated:
        return ""

    profile = getattr(request.user, "userprofile", None)

    if not profile:
        return ""

    return normalize_ip(profile.register_ip)


def get_locality_for_request(request):
    if not request.user.is_authenticated:
        return None, ""

    profile = getattr(request.user, "userprofile", None)

    if not profile:
        return None, ""

    ip = normalize_ip(profile.register_ip)
    locality = profile.locality

    if not locality:
        return None, ip

    if locality.approval_status != ApprovalStatus.APPROVED:
        return None, ip

    if not locality.is_active:
        return None, ip

    detected_key = (profile.detected_province_key or "").strip()
    locality_key = (locality.province_key or "").strip()

    if detected_key and locality_key and detected_key != locality_key:
        return None, ip

    return locality, ip