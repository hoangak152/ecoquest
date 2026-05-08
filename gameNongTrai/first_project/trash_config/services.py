from .models import LocalityIPRule, ApprovalStatus


from accounts.utils import normalize_ip


def get_user_register_ip(request):
    if not request.user.is_authenticated:
        return ""

    profile = getattr(request.user, "userprofile", None)

    if not profile:
        return ""

    return normalize_ip(profile.register_ip)

def get_locality_for_request(request):
    """
    So register_ip của user với IP rule của địa phương.
    """
    ip = get_user_register_ip(request)

    if not ip:
        return None, ""

    rules = LocalityIPRule.objects.select_related("locality").filter(
        locality__approval_status=ApprovalStatus.APPROVED,
        locality__is_active=True
    )

    for rule in rules:
        rule_ip = normalize_ip(rule.ip_prefix)

        if ip.startswith(rule_ip):
            return rule.locality, ip

    return None, ip