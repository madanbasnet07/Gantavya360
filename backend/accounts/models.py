from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Roles(models.TextChoices):
        USER = 'USER', 'Registered user'
        ADMIN = 'ADMIN', 'Administrator'

    role = models.CharField(max_length=16, choices=Roles.choices, default=Roles.USER)


class UserPreference(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='preferences')
    culture = models.PositiveSmallIntegerField(default=0)
    adventure = models.PositiveSmallIntegerField(default=0)
    wildlife = models.PositiveSmallIntegerField(default=0)
    sightseeing = models.PositiveSmallIntegerField(default=0)
    history = models.PositiveSmallIntegerField(default=0)
    travel_pace = models.CharField(max_length=20, blank=True)
    budget_npr = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    accommodation_preferences = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(culture__lte=5) & models.Q(adventure__lte=5) & models.Q(wildlife__lte=5) & models.Q(sightseeing__lte=5) & models.Q(history__lte=5), name='interests_0_to_5')]
