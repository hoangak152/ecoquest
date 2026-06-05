from django.urls import path

from accounts.views import collect_trash
from . import views
from .views import drop_trash, player_data, sell_trash
from django.contrib.auth import views as auth_views

urlpatterns = [
    path("game/", views.game, name="game"),
    path("guest/", views.guest_view, name="guest"),

    path(
        'accounts/password_reset/',
        auth_views.PasswordResetView.as_view(
            template_name='accounts/password_reset.html'
        ),
        name='password_reset'
    ),
    path(
        'accounts/password_reset_done/',
        auth_views.PasswordResetDoneView.as_view(
            template_name='accounts/password_reset_done.html'
        ),
        name='password_reset_done'
    ),
    path(
        'accounts/reset/<uidb64>/<token>/',
        auth_views.PasswordResetConfirmView.as_view(
            template_name='accounts/password_reset_confirm.html'
        ),
        name='password_reset_confirm'
    ),
    path(
        'accounts/reset_done/',
        auth_views.PasswordResetCompleteView.as_view(
            template_name='accounts/password_reset_complete.html'
        ),
        name='password_reset_complete'
    ),
    path("drop-trash/", drop_trash, name="drop_trash"),
    path("player-data/", views.player_data),
    path("sell-trash/", views.sell_trash),
    path("buy-item/", views.buy_item, name="buy_item"),
    path("inventory/", views.get_inventory, name="inventory"),
    path("use-pet/", views.use_pet, name="use_pet"),
    path("harvest/", views.harvest, name="harvest"),
    path("collect-trash/", collect_trash, name="collect_trash"),
    path("complete-level/", views.complete_level, name="complete_level"),
    path("bang-xep-hang/", views.leaderboard, name="leaderboard"),
    path('api/random-trash/', views.get_random_trash),
    path("leaderboard-data/", views.leaderboard_data, name="leaderboard_data"),
]