from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Roles(models.TextChoices):
        USER = 'USER', 'Registered user'
        ADMIN = 'ADMIN', 'Administrator'

    role = models.CharField(max_length=16, choices=Roles.choices, default=Roles.USER)
