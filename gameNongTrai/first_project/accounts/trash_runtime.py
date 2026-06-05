from django.apps import apps


DEFAULT_TRASH_TYPES = [
    {
        "key": "organic",
        "label": "RÁC HỮU CƠ",
        "short_label": "Hữu cơ",
        "color": "#4caf50",
        "truck_id": "truck_huuco",
        "truck_img": "/static/img/xe_huuco.png",
        "collection_days": ["2", "5"],
        "collection_day_labels": ["Thứ 2", "Thứ 5"],
    },
    {
        "key": "recycle",
        "label": "RÁC TÁI CHẾ",
        "short_label": "Tái chế",
        "color": "#2196f3",
        "truck_id": "truck_taiche",
        "truck_img": "/static/img/xe_taiche.png",
        "collection_days": ["7"],
        "collection_day_labels": ["Thứ 7"],
    },
    {
        "key": "hazard",
        "label": "RÁC NGUY HẠI",
        "short_label": "Nguy hại",
        "color": "#b71c1c",
        "truck_id": "truck_nguyhai",
        "truck_img": "/static/img/xe_nguyhai.png",
        "collection_days": ["3", "6"],
        "collection_day_labels": ["Thứ 3", "Thứ 6"],
    },
    {
        "key": "other",
        "label": "RÁC KHÁC",
        "short_label": "Khác",
        "color": "#ff9800",
        "truck_id": "truck_khac",
        "truck_img": "/static/img/xe_khac.png",
        "collection_days": ["1", "4"],
        "collection_day_labels": ["Chủ nhật", "Thứ 4"],
    },
]


DAY_TO_TYPE = {
    2: "organic",
    5: "organic",
    7: "recycle",
    3: "hazard",
    6: "hazard",
    1: "other",
    4: "other",
}


DAY_LABELS = {
    1: "Chủ nhật",
    2: "Thứ 2",
    3: "Thứ 3",
    4: "Thứ 4",
    5: "Thứ 5",
    6: "Thứ 6",
    7: "Thứ 7",
}


TYPE_META = {
    item["key"]: item
    for item in DEFAULT_TRASH_TYPES
}


TYPE_FIELD_NAMES = [
    "trash_type",
    "type",
    "trash_key",
    "trash_code",
    "category",
    "category_key",
    "key",
    "code",
    "slug",
    "name",
    "label",
    "title",
]


AREA_FIELD_NAMES = [
    "area_id",
    "locality_id",
    "region_id",
    "province_id",
    "city_id",
    "location_id",
    "admin_area_id",
    "ward_id",
    "district_id",
]


AREA_RELATION_NAMES = [
    "area",
    "locality",
    "region",
    "province",
    "city",
    "location",
    "admin_area",
    "ward",
    "district",
]


def type_from_day(day):
    try:
        day = int(day)
    except (TypeError, ValueError):
        return None

    return DAY_TO_TYPE.get(day)


def normalize_collection_days(value):
    if not value:
        return []

    if isinstance(value, (list, tuple, set)):
        raw_items = value
    else:
        raw_items = str(value).replace(";", ",").replace(" ", ",").split(",")

    valid_days = {str(day) for day in DAY_LABELS.keys()}
    days = []

    for raw in raw_items:
        day = str(raw).strip()

        if day in valid_days and day not in days:
            days.append(day)

    return days


def day_label(day):
    try:
        day = int(day)
    except (TypeError, ValueError):
        return ""

    return DAY_LABELS.get(day, "")


def collection_options_from_types(types):
    options = []

    for item in types:
        trash_type = item.get("key")

        if not trash_type:
            continue

        days = normalize_collection_days(item.get("collection_days"))
        truck_label = item.get("short_label") or item.get("label") or trash_type
        truck_img = item.get("truck_img", "")
        truck_id = item.get("truck_id", "")

        if days:
            for day in days:
                options.append({
                    "day": day,
                    "day_label": day_label(day),
                    "trash_type": trash_type,
                    "truck_label": truck_label,
                    "truck_img": truck_img,
                    "truck_id": truck_id,
                })
        else:
            options.append({
                "day": "",
                "day_label": "",
                "trash_type": trash_type,
                "truck_label": truck_label,
                "truck_img": truck_img,
                "truck_id": truck_id,
            })

    day_order = {
        "2": 1,
        "3": 2,
        "4": 3,
        "5": 4,
        "6": 5,
        "7": 6,
        "1": 7,
        "": 99,
    }

    options.sort(
        key=lambda item: (
            day_order.get(str(item.get("day", "")), 99),
            str(item.get("truck_label", ""))
        )
    )

    return options


def _normalize(value):
    if value is None:
        return None

    value = str(value).strip().lower()

    if not value:
        return None

    return value


def _normalize_type_key(value):
    value = _normalize(value)

    if not value:
        return None

    mapping = {
        "huuco": "organic",
        "huu_co": "organic",
        "hữu cơ": "organic",
        "rac huu co": "organic",
        "rác hữu cơ": "organic",
        "organic": "organic",

        "taiche": "recycle",
        "tai_che": "recycle",
        "tái chế": "recycle",
        "rac tai che": "recycle",
        "rác tái chế": "recycle",
        "recycle": "recycle",

        "nguyhai": "hazard",
        "nguy_hai": "hazard",
        "nguy hại": "hazard",
        "rac nguy hai": "hazard",
        "rác nguy hại": "hazard",
        "hazard": "hazard",

        "khac": "other",
        "khác": "other",
        "rac khac": "other",
        "rác khác": "other",
        "other": "other",
    }

    return mapping.get(value, value)


def _get_attr(obj, names, default=None):
    for name in names:
        if hasattr(obj, name):
            value = getattr(obj, name)

            if callable(value):
                try:
                    value = value()
                except TypeError:
                    pass

            if value not in [None, ""]:
                return value

    return default


def _values_from_relation_or_plain(value):
    values = set()

    if value is None:
        return values

    if isinstance(value, (str, int)):
        normalized = _normalize(value)
        if normalized:
            values.add(normalized)
        return values

    for attr in ["id", "pk", "code", "slug", "area_id", "locality_id", "name", "title"]:
        if hasattr(value, attr):
            try:
                raw = getattr(value, attr)
            except Exception:
                raw = None

            normalized = _normalize(raw)
            if normalized:
                values.add(normalized)

    normalized = _normalize(value)
    if normalized:
        values.add(normalized)

    return values


def _get_area_values(obj):
    values = set()

    if obj is None:
        return values

    for field in AREA_FIELD_NAMES:
        if hasattr(obj, field):
            values.update(_values_from_relation_or_plain(getattr(obj, field)))

    for field in AREA_RELATION_NAMES:
        if hasattr(obj, field):
            values.update(_values_from_relation_or_plain(getattr(obj, field)))

    return values


def _get_client_ip(request):
    """
    Lấy IP đã lưu trong database của account.

    Ưu tiên:
    - request.user.userprofile.register_ip
    - request.user.profile.register_ip
    - request.user.register_ip

    Không lấy REMOTE_ADDR nữa, vì khi test local thì mọi account đều là 127.0.0.1.
    Nếu account chưa có IP trong database thì trả rỗng để fallback về DEFAULT_TRASH_TYPES.
    """

    if not request or not getattr(request, "user", None):
        return ""

    user = request.user

    if not getattr(user, "is_authenticated", False):
        return ""

    profile = getattr(user, "userprofile", None) or getattr(user, "profile", None)

    if profile:
        register_ip = getattr(profile, "register_ip", None)

        if register_ip:
            return str(register_ip).strip()

    register_ip = getattr(user, "register_ip", None)

    if register_ip:
        return str(register_ip).strip()

    return ""


def _find_locality_values_by_request_ip(request):
    """
    Tìm địa phương theo IP hiện tại của người chơi.

    Nếu IP khớp LocalityIPRule:
    - lấy cấu hình của địa phương đó.

    Nếu IP không khớp LocalityIPRule nào:
    - trả set rỗng để fallback về DEFAULT_TRASH_TYPES.
    """

    user_ip = _normalize(_get_client_ip(request))

    if not user_ip:
        return set()

    try:
        LocalityIPRule = apps.get_model("trash_config", "LocalityIPRule")
    except LookupError:
        return set()

    try:
        rules = LocalityIPRule.objects.select_related("locality").all()
    except Exception:
        return set()

    matched = []

    for rule in rules:
        ip_prefix = _normalize(getattr(rule, "ip_prefix", ""))

        if not ip_prefix:
            continue

        # Cho phép IP chính xác hoặc dải IP.
        # 170.0.0.1 khớp 170.0.0.1
        # 192.168.1.25 khớp 192.168.1.
        if not user_ip.startswith(ip_prefix):
            continue

        locality = getattr(rule, "locality", None)

        if not locality:
            continue

        approval_status = getattr(locality, "approval_status", "approved")
        is_active = getattr(locality, "is_active", True)

        if approval_status != "approved":
            continue

        if not is_active:
            continue

        matched.append((len(ip_prefix), locality))

    if not matched:
        return set()

    # Nếu nhiều IP rule cùng khớp, lấy rule dài nhất.
    matched.sort(key=lambda item: item[0], reverse=True)

    locality = matched[0][1]

    return _values_from_relation_or_plain(locality)


def _get_user_area_values(request):
    """
    Lấy địa phương theo UserProfile.locality của tài khoản đang đăng nhập.
    Không dùng LocalityIPRule nữa.
    """

    if not request or not getattr(request, "user", None):
        return set()

    user = request.user

    if not getattr(user, "is_authenticated", False):
        return set()

    profile = getattr(user, "userprofile", None) or getattr(user, "profile", None)

    if not profile:
        return set()

    locality = getattr(profile, "locality", None)

    if not locality:
        return set()

    approval_status = getattr(locality, "approval_status", "approved")
    is_active = getattr(locality, "is_active", True)

    if approval_status != "approved":
        return set()

    if not is_active:
        return set()

    return _values_from_relation_or_plain(locality)

def _is_enabled(obj):
    for field in [
        "is_active",
        "active",
        "enabled",
        "is_enabled",
        "selected",
        "is_selected",
    ]:
        if hasattr(obj, field):
            return bool(getattr(obj, field))

    return True


def _item_from_key(key):
    key = _normalize_type_key(key)

    if not key:
        return None

    if key not in TYPE_META:
        return None

    return dict(TYPE_META[key])


def _read_from_model(app_label, model_name, user_area_values, debug):
    try:
        Model = apps.get_model(app_label, model_name)
    except LookupError:
        return []

    try:
        qs = Model.objects.all()
    except Exception:
        return []

    result = []

    for obj in qs:
        obj_area_values = _get_area_values(obj)

        debug["checked_configs"].append({
            "model": f"{app_label}.{model_name}",
            "object": str(obj),
            "object_area_values": sorted(obj_area_values),
        })

        if not user_area_values:
            continue

        if not obj_area_values.intersection(user_area_values):
            continue

        if not _is_enabled(obj):
            continue

        raw_type = _get_attr(obj, TYPE_FIELD_NAMES)
        item = _item_from_key(raw_type)

        if not item:
            continue

        label = _get_attr(obj, ["label", "name", "title"], None)
        short_label = _get_attr(obj, ["short_label", "short_name"], None)
        color = _get_attr(obj, ["color", "hex_color"], None)
        truck_img = _get_attr(obj, ["truck_img", "truck_image", "vehicle_img"], None)
        truck_id = _get_attr(obj, ["truck_id", "vehicle_id"], None)

        if label:
            text = str(label).strip()
            item["label"] = text.upper() if text.upper().startswith("RÁC") else "RÁC " + text.upper()

        if short_label:
            item["short_label"] = str(short_label)

        if color:
            item["color"] = str(color)

        if truck_img:
            try:
                item["truck_img"] = truck_img.url
            except Exception:
                item["truck_img"] = str(truck_img)

        if truck_id:
            item["truck_id"] = str(truck_id)

        day_field_names = ["collection_days", "collection_day", "days", "day"]

        if any(hasattr(obj, field_name) for field_name in day_field_names):
            raw_collection_days = _get_attr(obj, day_field_names, "")
            days = normalize_collection_days(raw_collection_days)
            item["collection_days"] = days
            item["collection_day_labels"] = [
                day_label(day)
                for day in days
                if day_label(day)
            ]

        result.append(item)

    return result


def _dedupe(items):
    seen = set()
    output = []

    for item in items:
        key = item.get("key")

        if not key or key in seen:
            continue

        seen.add(key)
        output.append(item)

    return output


def get_active_trash_config(request=None):
    user_area_values = _get_user_area_values(request)

    candidate_models = [
        ("trash_config", "LocalityBin"),
        ("trash_config", "BinTemplate"),
        ("trash_config", "TrashType"),
        ("trash_config", "TrashCategory"),
        ("trash_config", "TrashConfig"),
        ("trash_config", "LocalityTrashConfig"),
        ("trash_config", "RegionTrashConfig"),
        ("trash_config", "AreaTrashConfig"),
        ("trash_config", "AdminTrashConfig"),
        ("trash_config", "TrashTypeConfig"),

        ("accounts", "LocalityBin"),
        ("accounts", "BinTemplate"),
        ("accounts", "TrashType"),
        ("accounts", "TrashCategory"),
        ("accounts", "TrashConfig"),
        ("accounts", "LocalityTrashConfig"),
        ("accounts", "RegionTrashConfig"),
        ("accounts", "AreaTrashConfig"),
        ("accounts", "AdminTrashConfig"),
        ("accounts", "TrashTypeConfig"),
    ]

    debug = {
        "user_area_values": sorted(user_area_values),
        "checked_configs": [],
        "used_default": False,
    }

    items = []

    for app_label, model_name in candidate_models:
        items.extend(_read_from_model(app_label, model_name, user_area_values, debug))

    items = _dedupe(items)

    if not items:
        items = [dict(item) for item in DEFAULT_TRASH_TYPES]
        debug["used_default"] = True

    active_types = [
        item["key"]
        for item in items
        if item.get("key")
    ]

    return {
        "types": items,
        "active_types": active_types,
        "collection_options": collection_options_from_types(items),
        "area_id": sorted(user_area_values),
        "debug": debug,
    }