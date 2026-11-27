import logging

from django.db.models.signals import pre_save, post_save, post_delete
from django.db.models import Sum
from django.dispatch import receiver
from anthropic import APIError
from cars.models import Car, CarInventory
from claude_api.client import get_car_ai_bio

logger = logging.getLogger(__name__)

def car_inventory_update():
    cars_count = Car.objects.all().count()
    cars_value = Car.objects.aggregate(
        total_value=Sum('value')
    )['total_value']

    CarInventory.objects.create(
        cars_count=cars_count,
        cars_value=cars_value
    )

@receiver(pre_save, sender=Car)
def car_pre_save(sender, instance, **kwargs):
    if not instance.bio:
        try:
            instance.bio = get_car_ai_bio(
                instance.model, instance.brand, instance.model_year
            )
        except APIError:
            # Não impede o cadastro do carro se a API do Claude falhar
            logger.exception('Falha ao gerar a descrição do carro com o Claude')

@receiver(post_save, sender=Car)
def car_post_save(sender, instance, **kwargs):
    car_inventory_update()

@receiver(post_delete, sender=Car)
def car_post_delete(sender, instance, **kwargs):
    car_inventory_update()
