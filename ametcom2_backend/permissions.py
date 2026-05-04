from rest_framework import permissions
from ametcom2_backend.settings import JWT_AUTH
import jwt

class IsConfigPermission(permissions.BasePermission):
    message = "Vous n'avez pas les autorisations suffisantes"

    def has_permission(self, request, view):
        token = request.META.get('HTTP_AUTHORIZATION', None)
        if token:
            token = token.replace("Bearer ", "")
            user_data = jwt.decode(token, JWT_AUTH["JWT_SECRET_KEY"], JWT_AUTH["JWT_ALGORITHM"])
            if "is_config" in user_data:
                return user_data["is_config"]
        return False

class IsUserPermission(permissions.BasePermission):
    message = "Vous n'avez pas les autorisations suffisantes"

    def has_permission(self, request, view):
        token = request.META.get('HTTP_AUTHORIZATION', None)
        if token:
            token = token.replace("Bearer ", "")
            user_data = jwt.decode(token, JWT_AUTH["JWT_SECRET_KEY"], JWT_AUTH["JWT_ALGORITHM"])
            if "is_user" in user_data:
                return user_data["is_user"]
        return False

class IsStationPermission(permissions.BasePermission):
    message = "Vous n'avez pas les autorisations suffisantes"

    def has_permission(self, request, view):
        token = request.META.get('HTTP_AUTHORIZATION', None)
        if token:
            token = token.replace("Bearer ", "")
            user_data = jwt.decode(token, JWT_AUTH["JWT_SECRET_KEY"], JWT_AUTH["JWT_ALGORITHM"])
            if "is_station" in user_data:
                return user_data["is_station"]
        return False

class ConfigPermission(permissions.BasePermission):
    message = "Vous n'avez pas les autorisations suffisantes"
    def has_permission(self, request, view):
        token = request.META.get('HTTP_AUTHORIZATION', None)
        if token:
            token = token.replace("Bearer ", "")
            user_data = jwt.decode(token, JWT_AUTH["JWT_SECRET_KEY"], JWT_AUTH["JWT_ALGORITHM"])
            if "is_user" in user_data and "is_config" in user_data and "is_admin" in user_data:
                if request.method == 'GET':
                    return user_data["is_user"] or user_data["is_config"] or user_data["is_admin"]
                if request.method == 'POST':
                    return user_data["is_config"] or user_data["is_admin"]
                if request.method == 'PUT':
                    return user_data["is_config"] or user_data["is_admin"]
                if request.method == 'DELETE':
                    return user_data["is_config"] or user_data["is_admin"]
        return False