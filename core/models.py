from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from circuit.models import Circuit
from ttaaii.models import TTAAii
import uuid

class UserManager(BaseUserManager):
    def create_user(self, email, password, ttaaii, **extra_fields):
        if not email:
            raise ValueError("L'utilisateur doit posséder un email")
        user = self.model(email=self.normalize_email(email), **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        if ttaaii:
            user.ttaaii.set(ttaaii)
        return user
        
    def create_superuser(self, email, password, **extra_fields):
        user = self.create_user(email, password,[], **extra_fields)
        user.is_staff = True
        user.is_superuser = True
        user.save(using=self._db)
        return user

class User(AbstractBaseUser, PermissionsMixin):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(max_length=255, unique=True, blank=False, null=False)
    name = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    is_collecte = models.BooleanField(default=False)
    is_config = models.BooleanField(null=False)
    is_user = models.BooleanField(null=False)
    is_station = models.BooleanField(null=False)
    circuit = models.OneToOneField(Circuit, on_delete=models.SET_NULL, null=True)
    ttaaii = models.ManyToManyField(TTAAii, blank=True)

    objects = UserManager()

    USERNAME_FIELD = 'email'
