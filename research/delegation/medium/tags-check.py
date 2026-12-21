import json,os,sys,subprocess
from pathlib import Path
here=Path(__file__).resolve().parent
src=Path.cwd()
os.chdir(src/'api')
sys.path.insert(0,os.getcwd())
os.environ['DJANGO_SETTINGS_MODULE']='conduit.settings'
import django
from django.conf import settings
settings.DATABASES['default']['NAME']=':memory:'
settings.ALLOWED_HOSTS=['testserver']
settings.DEBUG=False
django.setup()
from django.core.management import call_command
from django.test import Client
from conduit.apps.authentication.models import User
from conduit.apps.articles.models import Article,Tag
call_command('migrate',verbosity=0,interactive=False)
user=User.objects.create_user('rob','rob@example.org')
client=Client(HTTP_AUTHORIZATION='Token '+user.token)
legacy=Tag.objects.create(tag='TeA',slug='tea')
def new(name):
    a=Article.objects.create(title=name,slug=name,description='desc',body='body',author=user.profile)
    a.tags.add(legacy)
    return a
one,two=new('one'),new('two')
def call(method,path='',**fields):
    try:
        url='/api/articles'+path
        r=client.get(url) if method=='get' else getattr(client,method)(url,json.dumps({'article':fields}),content_type='application/json')
        return r.status_code,json.loads(r.content)
    except Exception as e:
        return 500,{'error':type(e).__name__}
failed=[]
def check(key,ok):
    print('PASS' if ok else 'FAIL',key)
    if not ok:failed.append(key)
def listed(r,tags):
    return r[0] in (200,201) and sorted(r[1].get('article',{}).get('tagList',['?']))==sorted(tags)
check('old_detail',listed(call('get','/one'),['tea']))
check('filter',call('get','?tag=tea')[1].get('articlesCount')==2)
for i,value in enumerate([None,42,'tea',{'x':1},['unused',False],['unused',None],['unused',1]]):
    status,_=call('put','/one',title='altered',tagList=value)
    one.refresh_from_db()
    check('reject'+str(i),status==400 and one.title=='one' and list(one.tags.all())==[legacy] and Tag.objects.count()==1)
fields=dict(title='sample',description='desc',body='body')
bad=call('post',**fields,tagList=['orphan',{}])
check('atomic_create',bad[0]==400 and Article.objects.count()==2 and Tag.objects.count()==1)
created=call('post',**fields,tagList=[' TeA ','tea','  ','C++','c++'])
check('create',listed(created,['tea','c++']) and Tag.objects.filter(slug='tea').count()==1)
check('replace',listed(call('put','/one',tagList=[' x ','X','JAVA']),['x','java']))
check('preserve',listed(call('put','/one',title='next'),['x','java']))
check('clear',listed(call('put','/one',tagList=[]),[]))
check('isolated',list(two.tags.all())==[legacy])
raw=subprocess.check_output(['node',here/'tags-check.cjs'],cwd=src/'web',text=True,timeout=30)
for mode,row in zip(('create','update'),json.loads(raw)):
    init=[] if mode=='create' else ['tea','java']
    middle=['tea','c++','java'] if mode=='create' else ['tea','java','c++']
    check(mode+'_load',row['start']==init)
    check(mode+'_add',row['added']==middle and row['cleared'])
    check(mode+'_remove',row['removed']==middle[1:])
    sent=row.get('submitted',{})
    tags=sent.get('article',{}).get('tagList')
    check(mode+'_submit',sent.get('method')==mode and tags==middle[1:]+['tea'])
    response=call('post',**fields,tagList=tags) if mode=='create' else call('put','/two',tagList=tags)
    check(mode+'_roundtrip',listed(response,['tea','java','c++']))
sys.exit(bool(failed))
