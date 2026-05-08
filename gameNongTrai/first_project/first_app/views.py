from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.template.defaultfilters import title
from django.views import View
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.http import JsonResponse

import json
import random

from accounts.models import TrashItem, PlayerData
from accounts.models import Inventory, Trash
from accounts.trash_runtime import get_active_trash_config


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


@login_required
def game(request):
    player, _ = PlayerData.objects.get_or_create(user=request.user)

    level = player.current_level

    trash = TrashItem.objects.filter(
        player=player,
        level=player.current_level
    )

    return render(request, "game.html", {
        "coin": player.coin,
        "level": level,
        "trash_items": trash,
        "trash_type_config": get_active_trash_config(request),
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
    if request.method == "POST":
        data = json.loads(request.body or "{}")

        user = request.user
        price = data["price"]
        img = data["img"]
        name = data["name"]
        item_type = data["type"]

        player, _ = PlayerData.objects.get_or_create(user=user)

        if player.coin < price:
            return JsonResponse({
                "success": False,
                "message": "Not enough coin"
            })

        player.coin -= price
        player.save()

        item, created = Inventory.objects.get_or_create(
            user=user,
            name=name,
            img=img,
            type=item_type
        )

        if not created:
            item.count += 1
            item.save()

        return JsonResponse({
            "success": True,
            "coin": player.coin
        })

    return JsonResponse({"success": False, "error": "POST only"}, status=405)


def get_inventory(request):
    user = request.user
    items = Inventory.objects.filter(user=user)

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