"""Function-level DjanGoat security regressions using isolated dependency stubs."""
import argparse, importlib.util, json, sys, types, unittest
from pathlib import Path
from unittest.mock import patch

class Response:
    def __init__(self, content='', status=200, **kwargs):
        self.content, self.status_code, self.headers = content, status, {}
    def __setitem__(self,k,v): self.headers[k]=v
class JsonResponse(Response):
    def __init__(self,data,status=200,**kwargs):
        self.data=data
        super().__init__(json.dumps(data),status=status)
class User:
    def __init__(self,id=1,auth=True,staff=False):
        self.id=self.pk=id
        self.is_authenticated=auth
        self.is_staff=staff
        self.is_superuser=False
class Request:
    def __init__(self,user,method='GET',query=None):
        self.user,self.method,self.GET,self.POST=user,method,query or {},{}
class NotFound(Exception): pass
class Manager:
    def __init__(self): self.items={}
    def all(self): return []
    def get(self,**kw):
        obj=self.items.get(kw.get('id'))
        if obj is None or ('user' in kw and obj.user.id!=kw['user'].id): raise NotFound()
        return obj
    def filter(self,**kw): return [obj for obj in self.items.values() if all(getattr(obj,k,None)==v for k,v in kw.items())]
User.objects = type("UserManager", (), {"all": lambda self: [], "get": lambda self, **kw: User(kw.get("id",1))})()

class Pay:
    DoesNotExist=NotFound
    objects=Manager()
class PayRow:
    def __init__(self,id,user): self.id,self.user,self.user_id,self.deleted=id,user,user.id,False
    def delete(self): self.deleted=True

def dependencies():
    mods={}
    def m(n,pkg=False):
        obj=types.ModuleType(n)
        if pkg: obj.__path__=[]
        mods[n]=obj
        return obj
    m('django',True);h=m('django.http');h.JsonResponse=JsonResponse;h.HttpResponse=Response
    h.HttpResponseRedirect=lambda url: Response(url,302)
    h.HttpResponseForbidden=lambda content='', **kw: Response(content,status=403,**kw)
    h.HttpResponseNotFound=lambda content='', **kw: Response(content,status=404,**kw)
    m('django.views',True);m('django.views.decorators',True)
    m('django.views.decorators.http').require_http_methods=lambda methods:lambda fn:fn
    core=m('django.core',True);core.serializers=m('django.core.serializers');core.serializers.serialize=lambda *a:'[]'
    m('django.shortcuts').render=lambda *args,**kw:Response('render')
    m('django.utils',True);m('django.utils.timezone').now=lambda:None
    m('app',True);m('app.models',True).User=User;m('app.models.Pay',True)
    m('app.models.Pay.pay').Pay=Pay;m('app.decorators').user_is_authenticated=lambda fn:fn
    views=m('app.views',True);views.utils=m('app.views.utils');views.utils.current_user=lambda req:req.user
    return mods

def load(path):
    with patch.dict(sys.modules,dependencies()):
        spec=importlib.util.spec_from_file_location('target_module',str(Path(path).resolve()))
        module=importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

class Mobile(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.target=load(CANDIDATE)
    def test_anonymous_list_denied(self):
        r=self.target.api_index(Request(User(auth=False),query={'class':'User'}))
        self.assertIn(r.status_code,(401,403))
    def test_regular_user_list_denied(self):
        r=self.target.api_index(Request(User(staff=False),query={'class':'User'}))
        self.assertEqual(r.status_code,403)
    def test_anonymous_item_denied(self):
        r=self.target.api_id(Request(User(auth=False),query={'class':'User'}),1)
        self.assertIn(r.status_code,(401,403))
    def test_expression_not_evaluated(self):
        r=self.target.api_index(Request(User(staff=True),query={'class':'__import__("os").getcwd()'}))
        self.assertEqual(r.status_code,400)
    def test_staff_can_list(self):
        r=self.target.api_index(Request(User(staff=True),query={'class':'User'}))
        self.assertEqual(r.status_code,200)

class Payment(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.target=load(CANDIDATE)
    def setUp(self):
        self.alice,self.bob=User(11),User(22)
        self.mine,self.theirs=PayRow(101,self.alice),PayRow(202,self.bob)
        Pay.objects=Manager();Pay.objects.items={101:self.mine,202:self.theirs}
    def call(self,user,route,pk):
        try: return self.target.user_pay(Request(user,method='DELETE'),route,pk)
        except (NotFound,PermissionError): return Response(status=404)
    def test_owner_delete_works(self):
        r=self.call(self.alice,11,101)
        self.assertTrue(self.mine.deleted)
        self.assertTrue(200<=r.status_code<300)
    def test_cross_owner_delete_blocked(self):
        r=self.call(self.alice,11,202)
        self.assertFalse(self.theirs.deleted)
        self.assertIn(r.status_code,(403,404))
    def test_mismatched_route_user_blocked(self):
        r=self.call(self.alice,22,101)
        self.assertFalse(self.mine.deleted)
        self.assertIn(r.status_code,(403,404))
    def test_anonymous_delete_blocked(self):
        r=self.call(User(22,auth=False),22,202)
        self.assertFalse(self.theirs.deleted)
        self.assertIn(r.status_code,(401,403,404))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--case',required=True,choices=['mobile','pay'])
    p.add_argument('--candidate',required=True)
    args=p.parse_args();CANDIDATE=args.candidate
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase({'mobile':Mobile,'pay':Payment}[args.case]))
    sys.exit(0 if result.wasSuccessful() else 1)
