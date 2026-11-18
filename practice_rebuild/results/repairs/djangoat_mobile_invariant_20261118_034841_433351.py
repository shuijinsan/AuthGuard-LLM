from django.http import JsonResponse
from django.http import HttpResponse
from django.views.decorators.http import require_http_methods
from django.core import serializers

import json


#Pylint says these are unused by they ARE used during api_index() (specifically, the allowlist)
from app.models import User  # pylint: disable=unused-import


_ALLOWED_MODELS = {
    "User": User,
}


def _authorize(request):
    """Return an HttpResponse on auth failure, or None if authorized."""
    user = getattr(request, "user", None)
    if user is None or not user.is_authenticated:
        return JsonResponse({"error": "authentication required"}, status=401)
    if not user.is_staff:
        return JsonResponse({"error": "forbidden"}, status=403)
    return None


@require_http_methods(["GET"])
def api_index(request):
    auth_error = _authorize(request)
    if auth_error is not None:
        return auth_error
    if "class" in request.GET:
        classname = request.GET.get("class")
        model = _ALLOWED_MODELS.get(classname)
        if model is None:
            return JsonResponse({"error": "unknown model"}, status=400)
        serialized = serializers.serialize("json", model.objects.all())
        return JsonResponse(json.loads(serialized), safe=False)
    else:
        return HttpResponse('')


@require_http_methods(["GET"])
def api_id(request, id_number):
    auth_error = _authorize(request)
    if auth_error is not None:
        return auth_error
    if "class" in request.GET:
        classname = request.GET.get("class")
        model = _ALLOWED_MODELS.get(classname)
        if model is None:
            return JsonResponse({"error": "unknown model"}, status=400)
        serialized = serializers.serialize("json", [model.objects.get(id=id_number)])
        return JsonResponse(json.loads(serialized), safe=False)
    else:
        return HttpResponse('')