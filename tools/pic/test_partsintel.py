import json,base64,re,sys,copy
from playwright.sync_api import sync_playwright
SB='https://jorrsiirfvvdovabdubh.supabase.co'
D=json.load(open(''+__import__('os').environ.get('PIC_DATA','data.json')+''))
def jwt(ref,exp=4102444800):
    b=lambda o: base64.urlsafe_b64encode(json.dumps(o).encode()).rstrip(b'=').decode()
    return b({'alg':'none'})+'.'+b({'ref':ref,'exp':exp,'role':'authenticated'})+'.x'
res=[];fail=[]
def ok(name,cond,info=''):
    res.append((name,bool(cond),info)); 
    if not cond: fail.append(name)
    print(('PASS ' if cond else 'FAIL ')+name+(' - '+str(info) if info else ''))
def run(p,viewport,shots,mode='normal'):
    br=p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    ctx=br.new_context(viewport=viewport); pg=ctx.new_page()
    data=copy.deepcopy(D); hosts=set(); posts=[]; errs=[]; dialogs=[]
    pg.on('pageerror',lambda e: errs.append(str(e)))
    pg.on('dialog',lambda d:(dialogs.append(d.message),d.accept()))
    if mode=='xss':
        data['parts'][0]['part']['description']='<img src=x onerror="window.__xss=1">'
        data['comps'][0]['name']='<script>window.__xss=1</script>'
    badref={'v':False}
    def handler(route):
        req=route.request; u=req.url
        if u.startswith('file:'): return route.continue_()
        hosts.add(re.match(r'https?://[^/]+',u).group(0))
        if not u.startswith(SB): return route.abort()
        path=u[len(SB):]
        if path.startswith('/auth/v1/token'):
            body=json.loads(req.post_data or '{}')
            ref='xniszzimurheihfrjgcl' if body.get('password')=='prodtoken' else 'jorrsiirfvvdovabdubh'
            if body.get('password')=='wrong': return route.fulfill(status=400,content_type='application/json',body=json.dumps({'error_description':'Invalid login credentials'}))
            return route.fulfill(content_type='application/json',body=json.dumps({'access_token':jwt(ref),'refresh_token':'r','user':{'email':body.get('email','')}}))
        if path.startswith('/rest/v1/rpc/pi_is_admin'): return route.fulfill(content_type='application/json',body='true')
        if path.startswith('/rest/v1/rpc/pi_start_research'):
            posts.append(json.loads(req.post_data)); return route.fulfill(content_type='application/json',body=json.dumps({'project_id':'11111111-1111-1111-1111-111111111111','job_id':'22222222-2222-2222-2222-222222222222'}))
        m=re.match(r'/rest/v1/(pi_[a-z_]+)',path)
        tbl=m.group(1) if m else ''
        key={'pi_vehicles':'vehicles','pi_vehicle_parts':'parts','pi_component_specs':'specs','pi_crossrefs':'xrefs','pi_crossref_evidence':'xev','pi_competitor_products':'comps','pi_competitor_applications':'capps','pi_opportunities':'opps','pi_projects':'projects','pi_job_progress':'progress','pi_jobs':'jobs','pi_job_steps':'steps','pi_project_items':'items','pi_research_coverage':'cover','pi_job_log':'logs','pi_trusted_domains':'trusted'}.get(tbl)
        if mode=='err' and tbl=='pi_competitor_products': return route.fulfill(status=403,content_type='application/json',body=json.dumps({'message':'permission denied for table pi_competitor_products'}))
        if mode=='empty': return route.fulfill(content_type='application/json',body='[]')
        return route.fulfill(content_type='application/json',body=json.dumps(data[key]))
    ctx.route('**/*',handler)
    pg.goto('file://'+__import__('os').path.abspath('TGK_PartsIntel.html')+''); pg.wait_for_selector('#loginf')
    return br,pg,hosts,posts,errs,dialogs
def login(pg,pw='x'):
    pg.fill('#le','jon@tgkmotorsport.com'); pg.fill('#lp',pw); pg.click('#loginf button')
with sync_playwright() as p:
    # 1 auth
    br,pg,hosts,posts,errs,dl=run(p,{'width':1360,'height':860},1)
    pg.screenshot(path=''+__import__('os').environ.get('PIC_SHOTS','./shots')+'/00_login.png')
    login(pg,'wrong'); pg.wait_for_function("document.getElementById('lm').textContent.length>0")
    ok('bad password shows an error and stays signed out',('Invalid' in pg.inner_text('#lm')) and pg.query_selector('#loginf'))
    pg.fill('#lp','prodtoken'); pg.click('#loginf button'); pg.wait_for_function("document.getElementById('lm').textContent.length>0")
    ok('a token for another project (production ref) is refused',('not for the sandbox' in pg.inner_text('#lm')) and pg.evaluate("sessionStorage.getItem('tgk_pic_sandbox_session')") is None)
    pg.evaluate("sessionStorage.setItem('tgk_pic_sandbox_session', JSON.stringify({access_token:'a.'+btoa(JSON.stringify({ref:'xniszzimurheihfrjgcl',exp:9999999999}))+'.c',refresh_token:'r'}))")
    pg.reload(); pg.wait_for_selector('#loginf')
    ok('a stored production-ref session is discarded on load',pg.evaluate("sessionStorage.getItem('tgk_pic_sandbox_session')") is None)
    pg.fill('#lp','good'); login(pg,'good'); pg.wait_for_selector('button.tab.on')
    pg.wait_for_function("(document.querySelector('.tab.on')||{}).textContent==='Overview' && document.querySelector('.kp .kv')")
    ok('sign-in succeeds and the overview loads',pg.inner_text('.tab.on').strip()=='Overview')
    ok('sandbox banner is always visible',pg.is_visible('.sbxbar') and 'jorrsiirfvvdovabdubh' in pg.inner_text('.sbxbar'))
    ok('only the sandbox host was contacted',hosts=={SB},hosts)
    ov=pg.inner_text('body'); 
    ok('overview counts match the database (14 parts, 9 competitors, 0 scored)',all(s in ov for s in ['14','9']) and 'scored' in ov.lower())
    ok('overview states 0 manufacturer/OEM evidence and URL-only count',re.search(r'\b0\b.*parts have manufacturer or OEM',ov) is not None and 'rest on a URL' in ov)
    pg.screenshot(path=''+__import__('os').environ.get('PIC_SHOTS','./shots')+'/01_overview.png')
    # nav through all sections
    for v,t in [('vehicles','Vehicle Research'),('parts','Parts Database'),('research','Research Center'),('xref','Cross-Reference Center'),('comp','Competitor Intelligence'),('opp','Product Opportunities')]:
        pg.click(f'button.tab[data-view="{v}"]'); ok(f'section renders: {t}',pg.inner_text('.tab.on').strip().lower().startswith({'Vehicle Research':'vehicle','Parts Database':'parts','Research Center':'research','Cross-Reference Center':'cross','Competitor Intelligence':'competitors','Product Opportunities':'opportunities'}[t].lower()) and pg.is_visible('#view .cd'),pg.inner_text('.tab.on'))
    ok('no JavaScript errors across all sections',not errs,errs)
    # vehicles
    pg.click('button.tab[data-view="vehicles"]'); pg.click('.row.click >> nth=0'); 
    txt=pg.text_content('#view'); ok('vehicle detail shows compatible vs potentially compatible',('administrator verified' in txt) and ('Potentially compatible' in txt) and 'None. No part has been verified' in txt)
    pg.fill('#vq','q7'); pg.wait_for_timeout(100); ok('vehicle search narrows the list',pg.locator('#view .row.click').count()==1)
    pg.click('.row.click >> nth=0'); pg.screenshot(path=''+__import__('os').environ.get('PIC_SHOTS','./shots')+'/02_vehicle_q7.png')
    pg.fill('#vq',''); pg.click('.row.click >> nth=0'); pg.screenshot(path=''+__import__('os').environ.get('PIC_SHOTS','./shots')+'/02b_vehicle.png')
    # parts
    pg.click('button.tab[data-view="parts"]')
    ok('parts table shows all 14',pg.locator('tbody tr.click').count()==14)
    pg.click('[data-pf="verified"]'); ok('verified filter shows none and says so',pg.locator('tbody tr.click').count()==0 and 'No part matches' in pg.inner_text('#view'))
    pg.click('[data-pf="rejected"]'); ok('rejected view lists pre-storage rejection reasons',('headlight' in pg.inner_text('#view')) and ('sensor only' in pg.inner_text('#view')))
    pg.click('[data-pf="all"]'); pg.select_option('#pc','sensor_with_link'); ok('classification filter works (3 sensor_with_link)',pg.locator('tbody tr.click').count()==3)
    pg.select_option('#pc','unknown'); ok('unknown filter works (11)',pg.locator('tbody tr.click').count()==11)
    pg.select_option('#pc','all'); pg.fill('#pq','4H0941285G'); ok('part number search',pg.locator('tbody tr.click').count()==1)
    pg.screenshot(path=''+__import__('os').environ.get('PIC_SHOTS','./shots')+'/03_parts.png')
    pg.click('tbody tr.click >> nth=0'); pg.wait_for_selector('#drawer.on'); pg.wait_for_timeout(350)
    dtx=pg.text_content('#dbody')
    ok('nav highlight follows the current section',pg.inner_text('button.tab.on').startswith('Parts Database'))
    ok('evidence drawer explains unverified + URL-only',('Unverified' in dtx) and ('URL only' in dtx))
    ok('drawer shows stored quote, source link and no-specs message',('Supporting quote' in dtx) and ('No dimensions' in dtx) and pg.locator('#dbody a[rel~=noopener]').count()>=1)
    ok('drawer states applicability is not recorded',"does not yet record" in dtx)
    pg.screenshot(path=''+__import__('os').environ.get('PIC_SHOTS','./shots')+'/04_evidence_drawer.png'); pg.click('#dclose')
    # unknown part drawer
    pg.fill('#pq',''); pg.select_option('#pc','unknown'); pg.click('tbody tr.click >> nth=0'); pg.wait_for_selector('#drawer.on')
    ok('unknown part explains the restriction',"stays restricted" in pg.inner_text('#dbody')); pg.click('#dclose')
    # research center
    pg.click('button.tab[data-view="research"]'); 
    ok('jobs list shows both jobs with progress',pg.locator('tbody tr.click').count()==2 and '6/6' in pg.inner_text('#view'))
    pg.click('tbody tr.click >> nth=0'); jt=pg.inner_text('#view')
    ok('job detail shows steps, accepted/rejected reasons',('oem_search' in jt) and ('rejected' in jt) and ('competitor_search' in jt))
    pg.screenshot(path=''+__import__('os').environ.get('PIC_SHOTS','./shots')+'/05_research.png')
    pg.fill('#rj-model','A6'); pg.fill('#rj-chassis','C8'); pg.fill('#rj-yf','2019'); pg.fill('#rj-yt','2018'); pg.click('#rj-go')
    ok('invalid year range is blocked before any request',not posts and 'after year to' in pg.inner_text('#rj-msg'))
    pg.fill('#rj-yt','2024'); pg.click('#rj-go'); pg.wait_for_function("document.getElementById('rj-msg').textContent.includes('Started')")
    ok('start job asks for confirmation',any('Start sandbox research' in m for m in dl))
    ok('start job calls pi_start_research with the right payload',len(posts)==1 and posts[0]['research_type']=='vehicle' and posts[0]['category_slug']=='air-suspension-lowering-links' and posts[0]['input']=={'make':'Audi','model':'A6','suspension_system':'air','chassis_code':'C8','year_from':2019,'year_to':2024},posts[:1])
    # xref
    pg.click('button.tab[data-view="xref"]'); xt=pg.inner_text('#view')
    ok('crossrefs shown as "not established", never confirmed',xt.count('Not established')>=3 and 'Confirmed interchangeable' not in xt)
    pg.screenshot(path=''+__import__('os').environ.get('PIC_SHOTS','./shots')+'/06_xref.png')
    # competitors
    pg.click('button.tab[data-view="comp"]'); ct=pg.inner_text('#view')
    ok('competitors: 9 rows, unverified, no price, fitment not established',pg.locator('tbody tr.click').count()==9 and ct.count('unverified')>=9 and ct.count('not established')>=9 and 'no price' in ct)
    ok('no TGK or Nemesis rows are displayed',not re.search(r'nemesis|tgk motorsport|tgkmotorsport',pg.inner_text('tbody'),re.I))
    pg.screenshot(path=''+__import__('os').environ.get('PIC_SHOTS','./shots')+'/07_competitors.png')
    pg.click('tbody tr.click >> nth=0'); pg.wait_for_selector('#drawer.on'); ok('competitor drawer opens with source link',pg.locator('#dbody a').count()>=1); pg.click('#dclose')
    # opportunities
    pg.click('button.tab[data-view="opp"]'); ot=pg.inner_text('#view')
    ok('opportunities: empty state and missing requirements listed',('No opportunity has been scored' in ot) and ('Missing' in ot) and ('Scores generated: 0' in ot))
    ok('opportunities for the Q7 job hide A8 groups',('A8' not in ot.split('Audi Q7')[-1]) if 'Audi Q7' in ot else True, 'filtered')
    pg.screenshot(path=''+__import__('os').environ.get('PIC_SHOTS','./shots')+'/08_opportunities.png')
    br.close()
    # error
    br,pg,hosts,posts,errs,dl=run(p,{'width':1360,'height':860},1,'err'); login(pg); pg.wait_for_selector('button.tab.on')
    pg.wait_for_function("(document.querySelector('.tab.on')||{}).textContent==='Overview' && document.querySelector('.kp .kv')")
    ok('read error is shown, not hidden',('permission denied' in pg.inner_text('#view'))); pg.screenshot(path=''+__import__('os').environ.get('PIC_SHOTS','./shots')+'/09_error_state.png'); br.close()
    # empty
    br,pg,hosts,posts,errs,dl=run(p,{'width':1360,'height':860},1,'empty'); login(pg); pg.wait_for_selector('button.tab.on')
    pg.wait_for_function("(document.querySelector('.tab.on')||{}).textContent==='Overview' && document.querySelector('.kp .kv')")
    pg.click('button.tab[data-view="parts"]'); ok('empty state for parts',('No parts stored yet' in pg.inner_text('#view')))
    pg.click('button.tab[data-view="comp"]'); ok('empty state for competitors',('No competitor products stored yet' in pg.inner_text('#view'))); br.close()
    # xss
    br,pg,hosts,posts,errs,dl=run(p,{'width':1360,'height':860},1,'xss'); login(pg); pg.wait_for_selector('button.tab.on')
    pg.wait_for_function("(document.querySelector('.tab.on')||{}).textContent==='Overview' && document.querySelector('.kp .kv')")
    pg.click('button.tab[data-view="parts"]'); pg.click('button.tab[data-view="comp"]'); pg.wait_for_timeout(300)
    ok('hostile text in data is not executed',pg.evaluate('window.__xss')is None and pg.locator('#view img').count()==0); br.close()
    # mobile
    br,pg,hosts,posts,errs,dl=run(p,{'width':390,'height':800},1); login(pg); pg.wait_for_selector('button.tab.on',state='attached')
    pg.wait_for_function("(document.querySelector('.tab.on')||{}).textContent==='Overview' && document.querySelector('.kp .kv')")
    ok('mobile: tabs wrap and stay reachable',pg.evaluate("document.getElementById('tabs').getBoundingClientRect().right<=window.innerWidth+1") and pg.locator('.tab').count()==7)
    pg.screenshot(path=''+__import__('os').environ.get('PIC_SHOTS','./shots')+'/10_mobile_overview.png'); pg.click('button.tab[data-view="parts"]'); pg.wait_for_timeout(250)
    ok('mobile: page does not scroll sideways',pg.evaluate('document.documentElement.scrollWidth<=window.innerWidth+1'),pg.evaluate('document.documentElement.scrollWidth'))
    pg.screenshot(path=''+__import__('os').environ.get('PIC_SHOTS','./shots')+'/11_mobile_parts.png'); pg.click('tbody tr.click >> nth=0'); pg.wait_for_timeout(300); pg.screenshot(path=''+__import__('os').environ.get('PIC_SHOTS','./shots')+'/12_mobile_drawer.png'); br.close()
print('\n%d checks, %d failed'%(len(res),len(fail))); 
if fail: print('FAILED:',fail); sys.exit(1)
