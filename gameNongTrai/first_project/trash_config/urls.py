from django.urls import path
from . import views

app_name = "trash_config"

urlpatterns = [
    path("quan-tri/", views.local_dashboard, name="local_dashboard"),
    path("quan-tri/dia-phuong/", views.locality_create_or_update, name="locality_form"),
    path("quan-tri/rac/them/", views.trash_create, name="trash_create"),
    path("quan-tri/thung-rac/them/", views.bin_template_create, name="bin_template_create"),
    path("api/game-config/", views.game_config_api, name="game_config_api"),
    path("quan-tri/cau-hinh-game/",views.local_game_config,name="local_game_config"),
    path("quan-tri/luu-cau-hinh-game/",views.save_local_game_config,name="save_local_game_config"),
    path("quan-tri/bxh/reset/", views.reset_leaderboard, name="reset_leaderboard"),
]