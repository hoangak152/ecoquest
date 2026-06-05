from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from django.contrib.auth.signals import user_logged_in

from .models import PlayerData
from .utils import update_login_ip_and_locality

User = get_user_model()


@receiver(post_save, sender=User)
def create_player(sender, instance, created, **kwargs):
    if created:
        PlayerData.objects.create(user=instance)


@receiver(user_logged_in)
def update_user_profile_ip_and_locality(sender, request, user, **kwargs):
    try:
        update_login_ip_and_locality(request, user)
    except Exception:

        pass