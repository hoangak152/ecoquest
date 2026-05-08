def normalize_ip(ip):
    ip = (ip or "").strip()

    # localhost IPv6
    if ip in ["::1", "0:0:0:0:0:0:0:1", "localhost"]:
        return "127.0.0.1"

    # IPv4 mapped IPv6, ví dụ ::ffff:127.0.0.1
    if ip.startswith("::ffff:"):
        return ip.replace("::ffff:", "", 1)

    return ip


def get_client_ip(request):
    forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")

    if forwarded_for:
        ip = forwarded_for.split(",")[0].strip()
    else:
        ip = request.META.get("REMOTE_ADDR", "")

    return normalize_ip(ip)

def normalize_ip(ip):
    ip = (ip or "").strip()

    if ip in ["::1", "0:0:0:0:0:0:0:1", "localhost"]:
        return "127.0.0.1"

    if ip.startswith("::ffff:"):
        return ip.replace("::ffff:", "", 1)

    return ip
def save_register_ip_once(request, user):
    """
    Chỉ lưu IP lúc đăng ký.
    Nếu register_ip đã có rồi thì không ghi đè nữa.
    """
    from .models import UserProfile

    ip = get_client_ip(request)

    profile, _ = UserProfile.objects.get_or_create(user=user)

    if not profile.register_ip:
        profile.register_ip = ip
        profile.save(update_fields=["register_ip"])

    return normalize_ip(profile.register_ip)