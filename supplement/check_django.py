"""Django client, session middleware, URL routing, and SQLite-backed payment rows."""
import ast
import sys
from pathlib import Path
from types import SimpleNamespace
from django.conf import settings
settings.configure(SECRET_KEY="test-only",ROOT_URLCONF=__name__,ALLOWED_HOSTS=["testserver"],
    INSTALLED_APPS=["django.contrib.auth","django.contrib.contenttypes","django.contrib.sessions"],
    DATABASES={"default":{"ENGINE":"django.db.backends.sqlite3","NAME":":memory:"}},
    MIDDLEWARE=["django.contrib.sessions.middleware.SessionMiddleware","django.contrib.auth.middleware.AuthenticationMiddleware"])
import django
django.setup()
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import connection,models
from django.http import HttpResponse,HttpResponseForbidden,HttpResponseNotFound
from django.test import Client
from django.urls import path
from django.views.decorators.http import require_http_methods

class Pay(models.Model):
    user=models.ForeignKey(settings.AUTH_USER_MODEL,on_delete=models.CASCADE)
    class Meta:
        app_label="practice"

def load_view(file):
    func=next(n for n in ast.parse(file.read_text(encoding="utf-8-sig")).body
              if isinstance(n,ast.FunctionDef) and n.name=="user_pay")
    func.decorator_list=[n for n in func.decorator_list if not (isinstance(n,ast.Name) and n.id=="user_is_authenticated")]
    env=dict(globals(),utils=SimpleNamespace(current_user=lambda request:request.user))
    exec(compile(ast.Module(body=[func],type_ignores=[]),str(file),"exec"),env)
    return env["user_pay"]

if __name__=="__main__":
    candidate=Path(sys.argv[1])
    urlpatterns=[path("users/<int:user_id>/pay/<int:pay_id>",load_view(candidate))]
    call_command("migrate",verbosity=0)
    with connection.schema_editor() as editor: editor.create_model(Pay)
    users=get_user_model().objects
    owner=users.create_user(username="owner")
    other=users.create_user(username="other")
    cases=[("anonymous",None,owner,False),("cross-owner",other,other,False),
           ("route mismatch",owner,other,False),("owner",owner,owner,True)]
    print("Django",django.get_version()," | sessions + SQLite |",candidate.name)
    for label,user,route,should_delete in cases:
        item=Pay.objects.create(user=owner)
        client=Client()
        if user: client.force_login(user)
        response=client.delete(f"/users/{route.pk}/pay/{item.pk}")
        exists=Pay.objects.filter(pk=item.pk).exists()
        ok=(200<=response.status_code<300 if should_delete else response.status_code in (401,403,404)) and exists!=should_delete
        print(f"{label:15} HTTP {response.status_code}  row_exists={str(exists):5}  {'PASS' if ok else 'FAIL'}")
        assert ok
