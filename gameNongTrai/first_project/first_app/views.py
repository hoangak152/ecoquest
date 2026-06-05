from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.template.defaultfilters import title
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.http import JsonResponse
from django.db.models import Sum
import json
import random
from trash_config.models import LocalityIPRule
from accounts.models import TrashItem, PlayerData,LeaderboardRound, LeaderboardEntry, UserProfile
from accounts.models import Inventory, Trash
from accounts.trash_runtime import get_active_trash_config
from trash_config.services import get_locality_for_request
from django.views.decorators.cache import never_cache
def index(request):
    return render(request, 'index.html')


def about(request):
    return render(request, 'about.html')


def contact(request):
    return render(request, 'contact.html')


def duAn(request):
    return render(request, 'duAn.html')


@login_required
def gioHang(request):
    player, _ = PlayerData.objects.get_or_create(user=request.user)
    trash_list = TrashItem.objects.filter(player=player)

    return render(request, 'giohang.html', {
        "title": "store",
        "trash_list": trash_list,
        "trash_type_config": get_active_trash_config(request),
    })


def cuaHang(request):
    return render(request, 'cuaHang.html')


def guest_view(request):
    return render(request, "guest.html")


@login_required
def drop_trash(request):
    if request.method == "POST":
        player, _ = PlayerData.objects.get_or_create(user=request.user)

        trash_type = request.POST.get("trash_type")
        image = request.POST.get("image")

        trash_type_config = get_active_trash_config(request)
        active_types = set(trash_type_config["active_types"])

        if trash_type not in active_types:
            return JsonResponse({
                "success": False,
                "error": "Loại rác này chưa được bật trong trang quản trị.",
                "active_types": trash_type_config["active_types"],
                "types": trash_type_config["types"],
            }, status=400)

        trash, created = TrashItem.objects.get_or_create(
            player=player,
            trash_type=trash_type,
            image=image,
            level=player.current_level,
            defaults={"quantity": 1}
        )

        if not created:
            trash.quantity += 1
            trash.save()

        player.coin += 2
        player.save()

        return JsonResponse({
            "success": True,
            "coin": player.coin,
            "active_types": trash_type_config["active_types"],
            "types": trash_type_config["types"],
        })

    return JsonResponse({"success": False, "error": "POST only"}, status=405)

def get_user_profile(user):
    try:
        return user.userprofile
    except UserProfile.DoesNotExist:
        return None


def get_approved_ip_rules():
    return (
        LocalityIPRule.objects
        .select_related("locality")
        .filter(
            locality__approval_status="approved",
            locality__is_active=True
        )
        .exclude(ip_prefix="")
    )


def get_locality_by_ip(register_ip):
    register_ip = (register_ip or "").strip()

    if not register_ip:
        return None

    matched = []

    for rule in get_approved_ip_rules():
        prefix = (rule.ip_prefix or "").strip()

        if not prefix:
            continue

        if register_ip.startswith(prefix):
            matched.append((len(prefix), rule.locality))

    if not matched:
        return None

    matched.sort(key=lambda item: item[0], reverse=True)

    return matched[0][1]


def get_user_locality(user):
    profile = get_user_profile(user)

    if not profile:
        return None

    # Nếu account đã được gắn trực tiếp vào tỉnh
    if profile.locality:
        locality = profile.locality

        if locality.approval_status == "approved" and locality.is_active:
            return locality

    # Nếu không có locality trực tiếp thì xét IP đăng ký
    return get_locality_by_ip(profile.register_ip)


def get_user_ids_in_locality(locality):
    user_ids = set()

    if not locality:
        return user_ids

    # Account được gắn trực tiếp vào tỉnh
    user_ids.update(
        UserProfile.objects
        .filter(locality=locality)
        .values_list("user_id", flat=True)
    )

    # Account có register_ip khớp rule IP của tỉnh
    rules = get_approved_ip_rules().filter(locality=locality)

    for rule in rules:
        prefix = (rule.ip_prefix or "").strip()

        if not prefix:
            continue

        user_ids.update(
            UserProfile.objects
            .filter(register_ip__startswith=prefix)
            .values_list("user_id", flat=True)
        )

    return user_ids


def get_user_ids_in_any_locality():
    user_ids = set()

    # Account được gắn trực tiếp vào bất kỳ tỉnh nào đã duyệt
    user_ids.update(
        UserProfile.objects
        .filter(
            locality__approval_status="approved",
            locality__is_active=True
        )
        .values_list("user_id", flat=True)
    )

    # Account có IP khớp bất kỳ tỉnh nào đã duyệt
    for rule in get_approved_ip_rules():
        prefix = (rule.ip_prefix or "").strip()

        if not prefix:
            continue

        user_ids.update(
            UserProfile.objects
            .filter(register_ip__startswith=prefix)
            .values_list("user_id", flat=True)
        )

    return user_ids


def get_leaderboard_for_request(request, limit=10):
    current_locality = get_user_locality(request.user)

    leaderboard = PlayerData.objects.select_related("user").filter(
        classified_count__gt=0
    )

    if current_locality:
        # Có tỉnh phù hợp: chỉ xếp hạng trong tỉnh đó
        user_ids = get_user_ids_in_locality(current_locality)
        leaderboard = leaderboard.filter(user_id__in=user_ids)
        leaderboard_scope = current_locality.name
    else:
        # Không có tỉnh phù hợp: xếp hạng toàn bộ user ngoài các tỉnh
        province_user_ids = get_user_ids_in_any_locality()
        leaderboard = leaderboard.exclude(user_id__in=province_user_ids)
        leaderboard_scope = "Toàn hệ thống"

    leaderboard = leaderboard.order_by(
        "-classified_count",
        "user__username"
    )[:limit]

    return leaderboard, leaderboard_scope
@login_required
def game(request):
    player, _ = PlayerData.objects.get_or_create(user=request.user)

    level = player.current_level

    trash = TrashItem.objects.filter(
        player=player,
        level=player.current_level
    )

    leaderboard, leaderboard_scope = get_leaderboard_for_request(request)

    return render(request, "game.html", {
        "coin": player.coin,
        "level": level,
        "trash_items": trash,
        "trash_type_config": get_active_trash_config(request),
        "leaderboard": leaderboard,
        "leaderboard_scope": leaderboard_scope,
    })
@login_required
@never_cache
def leaderboard_data(request):
    leaderboard, leaderboard_scope = get_leaderboard_for_request(request)

    data = []

    for index, item in enumerate(leaderboard, start=1):
        data.append({
            "rank": index,
            "username": item.user.username,
            "classified_count": item.classified_count,
            "is_me": item.user_id == request.user.id,
        })

    return JsonResponse({
        "scope": leaderboard_scope,
        "items": data,
    })
@login_required
def player_data(request):
    player, _ = PlayerData.objects.get_or_create(user=request.user)

    trash_items = TrashItem.objects.filter(
        player=player,
        level=player.current_level
    )

    trash_type_config = get_active_trash_config(request)
    active_types = trash_type_config["active_types"]

    rows = 4
    cols = max(1, len(active_types))
    grid = [[None for _ in range(cols)] for _ in range(rows)]

    col_map = {
        trash_type: index
        for index, trash_type in enumerate(active_types)
    }

    row_index = {
        index: 0
        for index in range(cols)
    }

    for item in trash_items:
        col = col_map.get(item.trash_type)
        if col is None:
            continue

        row = row_index[col]
        if row < rows:
            grid[row][col] = {
                "img": item.image,
                "count": item.quantity,
                "type": item.trash_type,
            }
            row_index[col] += 1

    return JsonResponse({
        "coin": player.coin,
        "matrix": grid,
        "active_types": active_types,
        "types": trash_type_config["types"],
    })


@login_required
def sell_trash(request):
    if request.method == "POST":
        player, _ = PlayerData.objects.get_or_create(user=request.user)
        trash_items = TrashItem.objects.filter(player=player)

        total = 0
        for item in trash_items:
            total += item.quantity

        player.coin += total
        trash_items.delete()
        player.save()

        return JsonResponse({
            "coin": player.coin
        })

    return JsonResponse({"error": "POST only"}, status=405)


@csrf_exempt
def buy_item(request):
    if request.method != "POST":
        return JsonResponse({"success": False, "error": "POST only"}, status=405)

    try:
        data = json.loads(request.body or "{}")

        user = request.user
        price = int(data.get("price", 0))
        img = data.get("img")
        name = data.get("name")
        item_type = data.get("type")

        if not img or not name or not item_type or price <= 0:
            return JsonResponse({
                "success": False,
                "error": "Dữ liệu mua hàng không hợp lệ"
            }, status=400)

        player, _ = PlayerData.objects.get_or_create(user=user)

        if player.coin < price:
            return JsonResponse({
                "success": False,
                "message": "Not enough coin",
                "coin": player.coin
            })

        player.coin -= price
        player.save()

        # Gộp item theo user + img + type, không dùng name để tránh đổi ngôn ngữ bị tách ô
        same_items = Inventory.objects.filter(
            user=user,
            img=img,
            type=item_type
        )

        if same_items.exists():
            first_item = same_items.first()
            total_count = same_items.aggregate(total=Sum("count"))["total"] or 0

            first_item.name = name
            first_item.count = total_count + 1
            first_item.save()

            # Xóa các dòng bị trùng, chỉ giữ lại 1 ô duy nhất
            same_items.exclude(id=first_item.id).delete()

        else:
            Inventory.objects.create(
                user=user,
                name=name,
                img=img,
                type=item_type,
                count=1
            )

        return JsonResponse({
            "success": True,
            "coin": player.coin
        })

    except Exception as e:
        print("BUY ITEM ERROR:", e)

        return JsonResponse({
            "success": False,
            "error": str(e)
        }, status=500)


def get_inventory(request):
    user = request.user
    items = Inventory.objects.filter(user=user, count__gt=0)

    data = []
    for i in items:
        data.append({
            "id": i.id,
            "img": i.img,
            "count": i.count,
            "type": i.type
        })

    return JsonResponse({"items": data})


@login_required
def harvest(request):
    player, _ = PlayerData.objects.get_or_create(user=request.user)

    player.coin += 50
    player.save()

    return JsonResponse({
        "coin": player.coin
    })


@csrf_exempt
def use_pet(request):
    if request.method == "POST":
        try:
            pet_id = request.POST.get("pet_id")

            item = Inventory.objects.get(id=pet_id, user=request.user)

            if item.count <= 0:
                return JsonResponse({"success": False})

            item.count -= 1
            item.save()

            return JsonResponse({
                "success": True,
                "remaining": item.count
            })

        except Exception as e:
            print("ERROR use_pet:", e)
            return JsonResponse({
                "success": False,
                "error": str(e)
            })

    return JsonResponse({"success": False})


@login_required
@require_POST
def complete_level(request):
    player, _ = PlayerData.objects.get_or_create(user=request.user)

    player.coin += 10
    player.save()

    return JsonResponse({
        "success": True,
        "coin": player.coin
    })


def map_view(request):
    return render(request, "map.html")
@login_required
def leaderboard(request):
    locality, _ = get_locality_for_request(request)

    if locality:
        active_round = LeaderboardRound.objects.filter(
            locality=locality,
            is_active=True
        ).order_by("-created_at").first()

        leaderboard_title = f"BXH phân loại rác - {locality.name}"
        leaderboard_scope = locality.name

    else:
        active_round = LeaderboardRound.objects.filter(
            locality__isnull=True,
            is_active=True
        ).order_by("-created_at").first()

        leaderboard_title = "BXH phân loại rác - Tài khoản chưa có tỉnh"
        leaderboard_scope = "Tài khoản chưa có tỉnh"

    entries = []

    if active_round:
        entries = LeaderboardEntry.objects.filter(
            round=active_round,
            score__gt=0
        ).select_related(
            "user",
            "user__userprofile"
        )

        if locality:
            entries = entries.filter(
                user__userprofile__locality=locality
            )
        else:
            entries = entries.filter(
                user__userprofile__locality__isnull=True
            )

        entries = entries.order_by(
            "-score",
            "-correct_count",
            "wrong_count",
            "last_played"
        )[:50]

    return render(request, "leaderboard.html", {
        "locality": locality,
        "active_round": active_round,
        "entries": entries,
        "leaderboard_title": leaderboard_title,
        "leaderboard_scope": leaderboard_scope,
    })

def _trash_image_src(trash):
    if hasattr(trash.image, "url"):
        return trash.image.url
    return trash.image


def get_random_trash(request):
    trash_type_config = get_active_trash_config(request)
    active_types = trash_type_config["active_types"]

    all_trash = list(Trash.objects.filter(type__in=active_types))

    if not all_trash:
        return JsonResponse({
            "trash": [],
            "active_types": active_types,
            "types": trash_type_config["types"],
        })

    if len(all_trash) >= 9:
        selected = random.sample(all_trash, 9)
    else:
        selected = [random.choice(all_trash) for _ in range(9)]

    data = [
        {
            "id": f"r{i}",
            "src": _trash_image_src(t),
            "type": t.type,
            "snd": t.sound
        }
        for i, t in enumerate(selected)
    ]

    return JsonResponse({
        "trash": data,
        "active_types": active_types,
        "types": trash_type_config["types"],
    })


def get_level_trash(request):
    level = int(request.GET.get("level", 0))

    trash_type_config = get_active_trash_config(request)
    active_types = trash_type_config["active_types"]

    result = []

    for trash_type in active_types:
        items = list(Trash.objects.filter(type=trash_type))
        random.shuffle(items)
        result += items[:2]

    active_pool = list(Trash.objects.filter(type__in=active_types))

    if not active_pool:
        return JsonResponse({
            "trash": [],
            "active_types": active_types,
            "types": trash_type_config["types"],
        })

    while len(result) < 9:
        result.append(random.choice(active_pool))

    random.shuffle(result)

    data = [
        {
            "id": f"r{i}",
            "src": _trash_image_src(item),
            "type": item.type
        }
        for i, item in enumerate(result[:9])
    ]

    return JsonResponse({
        "trash": data,
        "active_types": active_types,
        "types": trash_type_config["types"],
    })