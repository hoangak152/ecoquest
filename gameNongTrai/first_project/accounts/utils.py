import ipaddress
import json
import unicodedata
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen


def normalize_ip(ip):
    ip = (ip or "").strip()

    if ip in ["::1", "0:0:0:0:0:0:0:1", "localhost"]:
        return "127.0.0.1"

    if ip.startswith("::ffff:"):
        return ip.replace("::ffff:", "", 1)

    return ip


def get_client_ip(request):
    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")

    if x_forwarded_for:
        ip = x_forwarded_for.split(",")[0].strip()
    else:
        ip = request.META.get("REMOTE_ADDR", "")

    return normalize_ip(ip)


def resolve_ip_locality(ip, timeout=3):
    """
    Đổi IP thành thành phố/địa phương.
    """
    ip = normalize_ip(ip)

    if not ip:
        return "-"

    try:
        ip_obj = ipaddress.ip_address(ip)
    except ValueError:
        return "-"

    if ip_obj.is_loopback:
        return "Localhost"

    if ip_obj.is_private:
        return "Mạng nội bộ"

    if ip_obj.is_link_local or ip_obj.is_reserved or ip_obj.is_multicast or ip_obj.is_unspecified:
        return "-"

    url = (
        f"http://ip-api.com/json/{quote(ip)}"
        "?fields=status,message,country,regionName,city"
    )

    try:
        request = Request(url, headers={"User-Agent": "NongTraiZuiZe/1.0"})
        with urlopen(request, timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError, OSError):
        return "-"

    if data.get("status") != "success":
        return "-"

    city = (data.get("city") or "").strip()
    region = (data.get("regionName") or "").strip()
    country = (data.get("country") or "").strip()
    if country.lower() in ["vietnam", "viet nam", "việt nam"]:
        return region or city or country or "-"

    return city or region or country or "-"


def save_register_ip_once(request, user):
    from .models import UserProfile

    ip = get_client_ip(request)
    province_name = resolve_ip_locality(ip)
    province_key = province_key_from_name(province_name)

    profile, _ = UserProfile.objects.get_or_create(user=user)

    fields_to_update = []

    if not profile.register_ip:
        profile.register_ip = ip
        fields_to_update.append("register_ip")

    profile.detected_province = province_name
    profile.detected_province_key = province_key
    fields_to_update.extend(["detected_province", "detected_province_key"])

    if not (profile.is_local_admin and profile.admin_approved):
        matched_locality = find_admin_locality_by_province_key(province_key)

        if matched_locality:
            profile.locality = matched_locality
        else:
            profile.locality = None

        fields_to_update.append("locality")

    if fields_to_update:
        profile.save(update_fields=list(set(fields_to_update)))

    return normalize_ip(profile.register_ip)

def normalize_place_name(value):
    value = str(value or "").strip().lower()

    value = unicodedata.normalize("NFD", value)
    value = "".join(
        char for char in value
        if unicodedata.category(char) != "Mn"
    )

    value = value.replace("đ", "d")
    value = value.replace(".", " ")
    value = value.replace("-", " ")

    return " ".join(value.split())
def province_key_from_name(value):
    name = normalize_place_name(value)

    if not name:
        return ""

    prefixes = [
        "tinh ",
        "thanh pho ",
        "tp ",
    ]

    suffixes = [
        " city",
        " province",
    ]

    for prefix in prefixes:
        if name.startswith(prefix):
            name = name[len(prefix):]

    for suffix in suffixes:
        if name.endswith(suffix):
            name = name[:-len(suffix)]

    aliases = {
        "ho chi minh city": "ho_chi_minh",
        "ho chi minh": "ho_chi_minh",
        "hcm": "ho_chi_minh",
        "tp hcm": "ho_chi_minh",
        "tphcm": "ho_chi_minh",
        "sai gon": "ho_chi_minh",
        "saigon": "ho_chi_minh",

        "ha noi": "ha_noi",
        "hanoi": "ha_noi",

        "da nang": "da_nang",
        "danang": "da_nang",

        "hai phong": "hai_phong",
        "haiphong": "hai_phong",

        "can tho": "can_tho",
        "cantho": "can_tho",

        "dong nai": "dong_nai",
        "binh duong": "binh_duong",
        "ba ria vung tau": "ba_ria_vung_tau",
        "brvt": "ba_ria_vung_tau",
    }

    if name in aliases:
        return aliases[name]

    return name.replace(" ", "_")
def find_admin_locality_by_province_key(province_key):
    """
    Tìm locality của tài khoản quản trị địa phương đã được duyệt
    có cùng province_key.
    """
    from .models import UserProfile
    from trash_config.models import ApprovalStatus

    province_key = (province_key or "").strip()

    if not province_key:
        return None

    admin_profile = UserProfile.objects.select_related("locality").filter(
        is_local_admin=True,
        admin_approved=True,
        locality__isnull=False,
        locality__province_key=province_key,
        locality__is_active=True,
        locality__approval_status=ApprovalStatus.APPROVED,
    ).first()

    if not admin_profile:
        return None

    return admin_profile.locality
def find_admin_locality_by_province_key(province_key):
    """
    Tìm locality của tài khoản quản trị địa phương đã được duyệt
    có cùng province_key.
    """
    from .models import UserProfile
    from trash_config.models import ApprovalStatus

    province_key = (province_key or "").strip()

    if not province_key:
        return None

    admin_profile = UserProfile.objects.select_related("locality").filter(
        is_local_admin=True,
        admin_approved=True,
        locality__isnull=False,
        locality__province_key=province_key,
        locality__is_active=True,
        locality__approval_status=ApprovalStatus.APPROVED,
    ).first()

    if not admin_profile:
        return None

    return admin_profile.locality


def update_login_ip_and_locality(request, user):
    """
    Mỗi lần user đăng nhập:
    - cập nhật IP
    - đổi IP ra tỉnh/thành
    - chuẩn hóa thành province_key
    - nếu match tỉnh đã duyệt thì gán locality
    - nếu không match thì xóa locality cũ
    """
    from .models import UserProfile

    profile, _ = UserProfile.objects.get_or_create(user=user)

    ip = get_client_ip(request)
    province_name = resolve_ip_locality(ip)
    province_key = province_key_from_name(province_name)

    profile.register_ip = ip
    profile.detected_province = province_name
    profile.detected_province_key = province_key

    fields_to_update = [
        "register_ip",
        "detected_province",
        "detected_province_key",
    ]

    if not (profile.is_local_admin and profile.admin_approved):
        matched_locality = find_admin_locality_by_province_key(province_key)

        if matched_locality:
            profile.locality = matched_locality
        else:
            profile.locality = None

        fields_to_update.append("locality")

    profile.save(update_fields=list(set(fields_to_update)))

    return profile