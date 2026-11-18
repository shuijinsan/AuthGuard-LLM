from django.http import JsonResponse
from django.http import HttpResponse
from django.views.decorators.http import require_http_methods
from django.core import serializers

import json


#Pylint says these are unused by they ARE used during api_index() (specifically, eval(classname))
from app.models import User  # pylint: disable=unused-import


ALLOWED_MODELS = {
    "User": User,
}


def _is_authenticated_staff(request):
    user = getattr(request, "user", None)
    return user is not None and user.is_authenticated and user.is_staff


@require_http_methods(["GET"])
def api_index(request):
    if not _is_authenticated_staff(request):
        user = getattr(request, "user", None)
        if user is None or not user.is_authenticated:
            return HttpResponse(status=401)
        return HttpResponse(status=403)
    if "class" in request.GET:
        classname = request.GET.get("class")
        model = ALLOWED_MODELS.get(classname)
        if model is None:
            return HttpResponse(status=400)
        serialized = serializers.serialize("json", model.objects.all())
        return JsonResponse(json.loads(serialized), safe=False)
    else:
        return HttpResponse('')


@require_http_methods(["GET"])
def api_id(request, id_number):
    if not _is_authenticated_staff(request):
        user = getattr(request, "user", None)
        if user is None or not user.is_authenticated:
            return HttpResponse(status=401)
        return HttpResponse(status=403)
    if "class" in request.GET:
        classname = request.GET.get("class")
        model = ALLOWED_MODELS.get(classname)
        if model is None:
            return HttpResponse(status=400)
        serialized = serializers.serialize("json", [model.objects.get(id=id_number)])
        return JsonResponse(json.loads(serialized), safe=False)
    else:
        return HttpResponse('')