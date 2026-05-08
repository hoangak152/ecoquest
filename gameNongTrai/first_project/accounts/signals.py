from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth import get_user_model
from .models import PlayerData

User = get_user_model()

@receiver(post_save, sender=User)
def create_player(sender, instance, created, **kwargs):
    if created:
        PlayerData.objects.create(user=instance)