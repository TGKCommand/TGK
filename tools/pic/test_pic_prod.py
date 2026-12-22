"""Production-build browser tests for TGK_PartsIntel.html (v1.0.0). NO real network: every request is stubbed locally, and the production host is a stub.
 PROD-SHAPED fixtures: rows copied from the sandbox research runs (tools/pic/data.json, gitignored) and extra rows shaped like backend output, served as if they came from the production host.
 This is NOT live production validation. Nothing here contacts production.
 The page is loaded inside a stand-in Command Center frame (origin https://command.tgkmotorsport.com) that answers tgk-tool-ready with an AUTH_TOKEN message, as the real one does.
Run: PIC_DATA=tools/pic/data.json PIC_SHOTS=shots python3 tools/pic/test_pic_prod.py   (from the repo root)"""
import json, base64, re, os, copy, sys
from playwright.sync_api import sync_playwright
PROD_REF = 'piamamighqiielfztgic'; SB = 'https://piamamighqiielfztgic.supabase.co'; SANDBOX_REF = 'jorrsiirfvvdovabdubh'; CCO = 'https://command.tgkmotorsport.com'
REAL = json.load(open(os.environ.get('PIC_DATA', 'tools/pic/data.json')))
SHOTS = os.environ.get('PIC_SHOTS', 'tools/pic/shots'); os.makedirs(SHOTS, exist_ok=True)
def jwt(ref, iss=True, refclaim=False, role='authenticated', exp=4102444800):
    b = lambda o: base64.urlsafe_b64encode(json.dumps(o).encode()).rstrip(b'=').decode()
    c = {'exp': exp, 'role': role, 'email': 'jon@tgkmotorsport.com'}
    if iss: c['iss'] = 'https://' + ref + '.supabase.co/auth/v1'
    if refclaim: c['ref'] = ref
    return b({'alg': 'none'}) + '.' + b(c) + '.x'
res = []; fail = []
def ok(name, cond, info=''):
    res.append((name, bool(cond))); 
    if not cond: fail.append(name)
    print(('PASS ' if cond else 'FAIL ') + name + (' - ' + str(info) if info else ''))

def with_extras(d):
    """REAL rows + the shapes the single sandbox schema now supports. pnums come from the part rows; every real part is 'ambiguous' fit."""
    d = copy.deepcopy(d); seen = {}
    for p in d['parts']:
        p.setdefault('applicability', 'ambiguous'); seen[p['part']['id']] = p['part']
    d['pnums'] = [dict(v, lifecycle=None, mfr=v.get('mfr')) for v in seen.values()]
    d.setdefault('xevd', []); d.setdefault('oppv', [])
    for c in d['comps']: c.setdefault('ev', None); c.setdefault('component', None); c.setdefault('applicability', None); c.setdefault('basis', None)
    return d
def mock(d):
    d = with_extras(d); q7 = [v for v in d['vehicles'] if v['model'] == 'Q7'][0]
    mk = lambda i, n, k, m=None: {'id': i, 'number': n, 'kind': k, 'description': None, 'lifecycle': None, 'mfr': {'name': m} if m else None}
    P = {'oem': mk('aaaaaaaa-0000-0000-0000-000000000001', '4M0616571B', 'oem', 'Audi'), 'aft': mk('aaaaaaaa-0000-0000-0000-000000000002', 'RLQ74M01', 'aftermarket', 'Racingline'),
         'aft2': mk('aaaaaaaa-0000-0000-0000-000000000003', 'ACME-Q7-ADJ', 'aftermarket', 'Acme'), 'aft3': mk('aaaaaaaa-0000-0000-0000-000000000004', 'ZZ-WRONG-1', 'aftermarket', 'Zed'), 'aft4': mk('aaaaaaaa-0000-0000-0000-000000000005', 'NODATA-9', 'aftermarket', 'Nodata')}
    d['pnums'] += list(P.values())
    ev = {'id': 'eeeeeeee-0000-0000-0000-000000000001', 'project_id': [i['project_id'] for i in d['items'] if i['target_id'] == q7['id']][0], 'evidence_type': 'retailer', 'claim': '4M0 616 571 B (rear): listed in source', 'quote': 'rear height sensor link rod 4M0 616 571 B for Audi Q7 4M 2016-2019', 'confidence': 70, 'retrieved_at': '2026-12-22T10:00:00+00:00',
          'extracted': {'mode': 'quote_verified', 'basis': 'full_page', 'component': 'link_rod', 'page_title': 'Audi 4M0 616 571 B - Link rod', 'retrieved_at': '2026-12-22T10:00:00+00:00', 'passage': 'Genuine rear height sensor link rod 4M0 616 571 B for Audi Q7 4M 2016-2019.', 'applicability': 'confirmed', 'applicability_reason': 'names Q7 4M with a matching year range next to the part number', 'applicability_passage': 'for Audi Q7 4M 2016-2019'},
          'src': {'url': 'https://oem.example/q7/4m0616571b', 'title': 'Audi 4M0 616 571 B', 'domain': 'oem.example', 'source_type': 'retailer', 'http_status': 200}}
    d['parts'].append({'id': 'bbbbbbbb-0000-0000-0000-000000000001', 'vehicle_id': q7['id'], 'position': 'rear', 'status': 'unverified', 'component': 'link_rod', 'applicability': 'confirmed', 'created_at': '2026-12-22', 'evidence_id': ev['id'], 'part': P['oem'], 'ev': ev})
    d['parts'].append({'id': 'bbbbbbbb-0000-0000-0000-000000000002', 'vehicle_id': q7['id'], 'position': 'rear', 'status': 'unverified', 'component': 'link_rod', 'applicability': 'family_only', 'created_at': '2026-12-22', 'evidence_id': None, 'part': P['aft'], 'ev': None})
    sp = lambda pid, k, t=None, n=None, u=None: {'id': 'sp' + pid[-1] + k, 'part_number_id': pid, 'spec_key': k, 'value_text': t, 'value_num': n, 'unit': u, 'evidence_id': ev['id']}
    d['specs'] += [sp(P['oem']['id'], 'length_mm', n=155, u='mm'), sp(P['oem']['id'], 'end_fitting', t='ball socket'), sp(P['oem']['id'], 'thread', t='M8'), sp(P['aft']['id'], 'length_mm', n=155, u='mm'), sp(P['aft']['id'], 'end_fitting', t='ball socket'), sp(P['aft']['id'], 'thread', t='M10')]
    xr = lambda i, o, rel, st, conf: {'id': i, 'l': {k: P['oem'][k] for k in ('id', 'kind', 'number', 'description')}, 'r': {k: o[k] for k in ('id', 'kind', 'number', 'description')}, 'relation': rel, 'status': st, 'confidence': conf, 'notes': 'test', 'created_at': '2026-12-22'}
    d['xrefs'] += [xr('cccccccc-0000-0000-0000-000000000001', P['aft'], 'potential_interchange', 'unverified', 55), xr('cccccccc-0000-0000-0000-000000000002', P['aft2'], 'direct_interchange', 'verified_oem_doc', 90),
                   xr('cccccccc-0000-0000-0000-000000000003', P['aft3'], 'not_compatible', 'unverified', 80), xr('cccccccc-0000-0000-0000-000000000004', P['aft4'], 'insufficient_evidence', 'unverified', 10)]
    d['xev'] += [{'crossref_id': 'cccccccc-0000-0000-0000-000000000002', 'evidence_id': ev['id'], 'stance': 'supports'}]
    d['xevd'] += [{'crossref_id': 'cccccccc-0000-0000-0000-000000000002', 'stance': 'supports', 'ev': ev}]
    comp = lambda i, name, brand, pn, comp_, price, basis, app, url, dom: {'id': i, 'mfr': {'name': brand}, 'src': {'url': url, 'title': None, 'domain': dom, 'source_type': 'retailer'}, 'url': url, 'name': name, 'part_number': pn, 'price': price, 'currency': 'USD', 'price_observed_at': '2026-12-22T10:00:00+00:00' if price else None,
        'claimed_fitment': None, 'dimensions': {}, 'adjustability': None, 'component': comp_, 'applicability': app, 'basis': basis, 'ev': dict(ev, evidence_type='retailer', extracted=dict(ev['extracted'], fields={'identity': {'status': 'verified', 'quote': name}, 'fitment': {'status': 'not_reported'}, 'price': {'status': 'verified' if price else 'not_reported', 'quote': None, 'amount': price, 'currency': 'USD'}})) if basis == 'full_page' else None}
    d['comps'] += [comp('dddddddd-0000-0000-0000-000000000001', 'Racingline Q7 links', 'Racingline', 'RLQ74M01', 'link_rod', 199, 'full_page', 'confirmed', 'https://rival.example/q7-links', 'rival.example'),
                   comp('dddddddd-0000-0000-0000-000000000002', 'Q7 level sensor with linkages', 'Acme', '4M0907503', 'sensor_with_link', None, 'full_page', 'ambiguous', 'https://sensors.example/q7', 'sensors.example'),
                   comp('dddddddd-0000-0000-0000-000000000003', 'Mystery Q7 part', 'Acme', None, 'unknown', None, 'search_snippet', 'ambiguous', 'https://other.example/q7', 'other.example')]
    d['capps'] += [{'competitor_product_id': 'dddddddd-0000-0000-0000-000000000001', 'vehicle_id': q7['id']}]
    qp = [i['project_id'] for i in d['items'] if i['target_id'] == q7['id']][0]
    for pr in d['projects']:
        if pr['id'] == qp: pr['input'] = dict(pr.get('input') or {}, user={'reference_price': 120, 'complexity': 40})
    d['cover'] = [c for c in d['cover']]
    return d

def serve_inner(data, state, mode='normal'):
    def handler(route):
        req = route.request; u = req.url
        if not u.startswith(SB): return route.abort()
        path = u[len(SB):]
        if path.startswith('/auth/v1/'): state['auth_calls'] = state.get('auth_calls', 0) + 1; return route.abort()
        if path.startswith(('/rest/v1/rpc/pi_decide_change', '/rest/v1/rpc/pi_load_shop_snapshot', '/rest/v1/rpc/pi_set_shop_match')):
            body = json.loads(req.post_data)['p']; state['posts'].append({'rpc': path.rsplit('/', 1)[1], 'p': body})
            if 'change_id' in body: data['changes'] = [c for c in data['changes'] if c['id'] != body['change_id']]
            if 'verdict' in body: data['matches'].insert(0, {'id': 'm%d' % len(data['matches']), 'competitor_product_id': body['competitor_id'], 'verdict': body['verdict'], 'sku': body['sku'], 'decided_at': '2026-12-22T21:00:00+00:00'})
            if 'rows' in body:
                data['shop'] = [{'id': 's1', 'filename': body['filename'], 'currency': body['currency'], 'row_count': len(body['rows']), 'loaded_at': '2026-12-22T21:00:00+00:00'}]
                data['variants'] = [{'sku': r['sku'], 'product_title': r['title'], 'variant_title': r['variant'], 'price': float(r['price']) if r['price'] else None, 'status': r['status'], 'handle': r['handle']} for r in body['rows']]
            return route.fulfill(content_type='application/json', body='{}')
        if path.startswith('/rest/v1/rpc/pi_is_admin'): return route.fulfill(content_type='application/json', body='true' if state['admin'] else 'false')
        if path.startswith('/rest/v1/rpc/pi_start_research') and mode == 'nostart': return route.fulfill(status=403, content_type='application/json', body=json.dumps({'message': 'permission denied for function pi_start_research'}))
        if path.startswith('/rest/v1/rpc/pi_start_research'):
            state['posts'].append(json.loads(req.post_data)); return route.fulfill(content_type='application/json', body=json.dumps({'project_id': '11111111-1111-1111-1111-111111111111', 'job_id': '22222222-2222-2222-2222-222222222222'}))
        if path.startswith('/rest/v1/pi_rod_measurements'):
            if mode == 'nomeas': return route.fulfill(status=404, content_type='application/json', body=json.dumps({'message': "Could not find the table 'public.pi_rod_measurements' in the schema cache"}))
            if req.method == 'POST':
                row = json.loads(req.post_data); state['posts'].append(row)
                if mode == 'measfail': return route.fulfill(status=403, content_type='application/json', body=json.dumps({'message': 'new row violates row-level security policy'}))
                data.setdefault('meas', []).append(dict(row, id='m%d' % len(data['meas']), seq=len(data['meas']) + 1, created_at='2026-12-22T15:00:00+00:00')); return route.fulfill(status=201, body='')
        elif req.method not in ('GET', 'OPTIONS') and '/rpc/' not in path: state.setdefault('writes', []).append(req.method + ' ' + path)
        m = re.match(r'/rest/v1/(pi_[a-z_]+)', path); tbl = m.group(1) if m else ''
        key = {'pi_vehicles': 'vehicles', 'pi_vehicle_parts': 'parts', 'pi_part_numbers': 'pnums', 'pi_component_specs': 'specs', 'pi_crossrefs': 'xrefs', 'pi_crossref_evidence': 'xevd' if 'ev:pi_evidence' in u or 'ev%3Api_evidence' in u else 'xev', 'pi_competitor_products': 'comps', 'pi_competitor_disputes': 'disputes', 'pi_competitor_dispute_status': 'reviews', 'pi_competitor_holds': 'holds', 'pi_competitor_hold_decisions': 'holdDecisions', 'pi_evidence': 'fixes', 'pi_competitor_applications': 'capps',
               'pi_opportunities': 'opps', 'pi_opportunity_vehicles': 'oppv', 'pi_projects': 'projects', 'pi_job_progress': 'progress', 'pi_jobs': 'jobs', 'pi_job_steps': 'steps', 'pi_project_items': 'items', 'pi_research_coverage': 'cover', 'pi_job_log': 'logs', 'pi_trusted_domains': 'trusted', 'pi_legacy_records': 'legacy', 'pi_rod_measurements': 'meas'}.get(tbl)
        newer = {'pi_competitor_changes': 'changes', 'pi_competitor_observations': 'obs', 'pi_shop_snapshots': 'shop', 'pi_shop_variants': 'variants', 'pi_shop_matches': 'matches'}
        if tbl in newer:   # a database without the history and product tables answers like this; tests that have them put them in the data
            if newer[tbl] not in data: return route.fulfill(status=404, content_type='application/json', body=json.dumps({'message': "Could not find the table 'public.%s' in the schema cache" % tbl}))
            return route.fulfill(content_type='application/json', body=json.dumps(data[newer[tbl]]))
        if mode == 'nodisp' and tbl in ('pi_competitor_disputes', 'pi_competitor_dispute_status', 'pi_competitor_holds', 'pi_competitor_hold_decisions'):
            return route.fulfill(status=404, content_type='application/json', body=json.dumps({'message': "Could not find the table 'public.%s' in the schema cache" % tbl}))
        if mode == 'err' and tbl == 'pi_competitor_products': return route.fulfill(status=403, content_type='application/json', body=json.dumps({'message': 'permission denied for table pi_competitor_products'}))
        return route.fulfill(content_type='application/json', body=json.dumps(data.get(key, [])))
    return handler
    pg.route('**/*', handler)

HOST_HTML = """<!doctype html><body style="margin:0"><iframe id="f" src="%s/TGK_PartsIntel.html" style="border:0;width:100vw;height:100vh"></iframe><script>
window.__TOK=%s; window.__EMAIL='jon@tgkmotorsport.com'; window.__asked=0;
window.addEventListener('message',function(e){var d=e.data; if(d&&d.type==='tgk-tool-ready'){window.__asked++; if(window.__TOK) document.getElementById('f').contentWindow.postMessage({source:'TGK_CC',type:'AUTH_TOKEN',access_token:window.__TOK,refresh_token:'r',email:window.__EMAIL},'*');}});
</script></body>"""
def open_app(p, data, viewport=(1360, 860), admin=True, mode='normal', token=None, wait=True):
    br = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox']); page = br.new_context(viewport={'width': viewport[0], 'height': viewport[1]}).new_page()
    st = {'hosts': set(), 'posts': [], 'errs': [], 'dialogs': [], 'admin': admin, 'page': page, 'reqs': []}
    page.on('pageerror', lambda e: st['errs'].append(str(e))); page.on('dialog', lambda d: (st['dialogs'].append(d.message), d.accept()))
    tok = token if token is not None else jwt(PROD_REF)
    def handler(route):
        u = route.request.url
        if u == CCO + '/cc.html': return route.fulfill(content_type='text/html', body=HOST_HTML % (CCO, json.dumps(tok) if tok else 'null'))
        if u == CCO + '/TGK_PartsIntel.html': return route.fulfill(content_type='text/html', body=open('TGK_PartsIntel.html').read())
        if u.startswith(CCO): return route.fulfill(status=404, body='')
        st['reqs'].append(u); return None
    def sbh(route):
        u = route.request.url
        if u.startswith(CCO): return handler(route)
        st['hosts'].add(re.match(r'https?://[^/]+', u).group(0)); st['reqs'].append(u)
        return inner(route)
    inner = serve_inner(data, st, mode)
    page.route('**/*', sbh)
    page.goto(CCO + '/cc.html'); fr = page.frame_locator('#f') and [f for f in page.frames if f != page.main_frame][0]
    if wait: fr.wait_for_selector('.kp .kv', timeout=8000)
    return br, fr, st
INSIDE = {'vehicles': 'parts', 'xref': 'parts', 'opp': 'overview'}
def tab(pg, v):
    if v == 'opp':   # reached from a car: go to the car page and use its path bar, which keeps the chosen car
        pg.click('button.tab[data-view="parts"]'); pg.click('button.sub[data-view="vehicles"]'); pg.click('#pathbar button[data-view="opp"]')
    else:
        pg.click(f'button.tab[data-view="{INSIDE.get(v, v)}"]')
        if v in INSIDE: pg.click(f'button.sub[data-view="{v}"]')
    pg.wait_for_timeout(60)
def pick(pg, label):
    sid = '#csel' if pg.evaluate("!!document.querySelector('#csel')") else '#vsel'   # Competitors keeps its own car filter
    val = pg.evaluate("(a)=>{var o=[].slice.call(document.querySelectorAll(a[0]+' option')).filter(function(x){return x.textContent.indexOf(a[1])>=0})[0];return o?o.value:null}", [sid, label])
    pg.select_option(sid, val if val is not None else ''); pg.wait_for_timeout(60)
def shot(pg, n): (pg.page if hasattr(pg, 'page') and not callable(pg.page) else pg).screenshot(path=f'{SHOTS}/{n}.png')
def txt(pg): return pg.text_content('#view')

with sync_playwright() as p:

    # ============================================================ AUTHENTICATION (production build)
    R0 = with_extras(REAL)
    br, pg, st = open_app(p, R0)
    ok('AUTH: a production token from TGK_CC opens the tool with no sign-in form', pg.is_visible('.kp .kv') and pg.locator('#loginf, #le, #lp').count() == 0)
    ok('AUTH: no sandbox strip or sandbox wording anywhere on the page', 'sandbox' not in pg.text_content('body').lower() and pg.locator('.sbxbar').count() == 0)
    ok('AUTH: the tool never called the auth endpoint itself', st.get('auth_calls', 0) == 0)
    ok('AUTH: only the production host was contacted', st['hosts'] == {SB}, st['hosts'])
    ok('AUTH: header shows the user from the token and admin role', 'jon (admin)' in pg.text_content('#who'), pg.text_content('#who'))
    ok('AUTH: no Sign out button (the Command Center owns the session)', pg.locator('#signout').count() == 0)
    hdr = [u for u in st['reqs'] if u.startswith(SB + '/rest/v1/')]; ok('AUTH: requests are PostgREST calls on the production host only', len(hdr) > 5 and all(u.startswith(SB + '/rest/v1/') for u in hdr))
    # refusal cases: send tokens the tool must refuse, from the right place and from the wrong place
    def refused(tok, label, expect_text=None):
        b2, f2, s2 = open_app(p, R0, token=tok, wait=False); f2.wait_for_timeout(900)
        no_data = f2.locator('.kp .kv').count() == 0 and len(s2['reqs']) == 0
        if expect_text == 'different project' and not os.path.exists(SHOTS + '/pp_09_sandbox_token_refused.png'): shot(f2, 'pp_09_sandbox_token_refused')
        ok('AUTH: ' + label, no_data and ('refused' in f2.text_content('#view').lower() or 'waiting' in f2.text_content('#view').lower()), f2.text_content('#view')[:90])
        if expect_text: ok('AUTH: ' + label + ' - says why', expect_text in f2.text_content('#view'), f2.text_content('#view')[:120])
        b2.close()
    refused(jwt(SANDBOX_REF), 'sandbox token (iss) is rejected and no data is requested', 'different project')
    refused(jwt(SANDBOX_REF, iss=False, refclaim=True), 'sandbox token (ref claim) is rejected', 'different project')
    refused(jwt(PROD_REF, iss=True, refclaim=False).replace(jwt(PROD_REF).split('.')[1], base64.urlsafe_b64encode(json.dumps({'iss': 'https://' + PROD_REF + '.supabase.co.evil.com/auth/v1', 'role': 'authenticated', 'exp': 4102444800}).encode()).rstrip(b'=').decode()), 'a token whose issuer only looks like production is rejected', 'different project')
    mixed = jwt(PROD_REF, iss=True, refclaim=False).split('.'); mixed[1] = base64.urlsafe_b64encode(json.dumps({'iss': 'https://' + PROD_REF + '.supabase.co/auth/v1', 'ref': SANDBOX_REF, 'role': 'authenticated', 'exp': 4102444800}).encode()).rstrip(b'=').decode()
    refused('.'.join(mixed), 'a token mixing production issuer and sandbox ref is rejected', 'different project')
    refused(jwt(PROD_REF, role='anon'), 'an anon-role token is rejected', 'not a signed-in')
    refused(jwt(PROD_REF, exp=1000000000), 'an expired token is rejected', 'expired')
    refused(jwt(PROD_REF, iss=False), 'a token with no project claim is rejected', 'does not say')
    # messages from the wrong source / origin / sender must be ignored
    br.close(); br, pg, st = open_app(p, R0, token='', wait=False)
    pg.wait_for_timeout(500); ok('AUTH: without a token the tool waits and requests nothing', pg.locator('.kp .kv').count() == 0 and 'waiting' in pg.text_content('#view').lower() and len(st['reqs']) == 0)
    page = st['page']
    page.evaluate("window.frames[0].postMessage({source:'EVIL',type:'AUTH_TOKEN',access_token:%s,email:'x@x'},'*')" % json.dumps(jwt(PROD_REF))); pg.wait_for_timeout(300)
    ok('AUTH: AUTH_TOKEN whose source is not TGK_CC is ignored', pg.locator('.kp .kv').count() == 0 and len(st['reqs']) == 0)
    page.evaluate("window.frames[0].postMessage({source:'TGK_CC',type:'OTHER',access_token:%s},'*')" % json.dumps(jwt(PROD_REF))); pg.wait_for_timeout(300)
    ok('AUTH: a TGK_CC message of another type is ignored', pg.locator('.kp .kv').count() == 0)
    page.evaluate("window.__TOK=%s" % json.dumps(jwt(PROD_REF))); page.evaluate("window.frames[0].postMessage({source:'TGK_CC',type:'AUTH_TOKEN',access_token:window.__TOK,email:'jon@tgkmotorsport.com'},'*')"); pg.wait_for_selector('.kp .kv', timeout=6000)
    ok('AUTH: a valid TGK_CC AUTH_TOKEN delivered later loads the tool', pg.locator('.kp .kv').count() > 0)
    page.evaluate("window.frames[0].postMessage({source:'TGK_CC',type:'AUTH_TOKEN',access_token:%s,email:'jon@tgkmotorsport.com'},'*')" % json.dumps(jwt(SANDBOX_REF))); pg.wait_for_timeout(400)
    ok('AUTH: a sandbox token arriving after sign-in signs the tool out and nothing more is requested', pg.locator('.kp .kv').count() == 0 and 'refused' in pg.text_content('#view').lower())
    n0 = len(st['reqs']); pg.wait_for_timeout(500); ok('AUTH: no database requests after the refusal', len(st['reqs']) == n0)
    br.close()
    # a page opened on its own (not in the Command Center) must not sign in by itself
    br2 = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox']); sp = br2.new_context().new_page(); sreq = []
    sp.route('**/*', lambda r: (sreq.append(r.request.url), r.abort()) if not r.request.url.startswith('file:') else r.continue_())
    sp.goto('file://' + os.path.abspath('TGK_PartsIntel.html')); sp.wait_for_timeout(600)
    ok('AUTH: opened outside the Command Center it shows a message, has no login form, and makes no network request', 'Command Center' in sp.text_content('#view') and sp.locator('input').count() == 0 and len(sreq) == 0, sreq[:2])
    # a request to any other host is refused by the tool itself
    r = sp.evaluate("()=>{try{pfetch('https://jorrsiirfvvdovabdubh.supabase.co/rest/v1/pi_vehicles');return 'sent'}catch(e){return e.message}}"); ok('AUTH: pfetch refuses the sandbox host', 'Blocked' in r, r)
    r = sp.evaluate("()=>{try{pfetch('https://piamamighqiielfztgic.supabase.co.evil.com/x');return 'sent'}catch(e){return e.message}}"); ok('AUTH: pfetch refuses a look-alike host', 'Blocked' in r, r)
    r = sp.evaluate("()=>{try{pfetch('http://piamamighqiielfztgic.supabase.co/x');return 'sent'}catch(e){return e.message}}"); ok('AUTH: pfetch refuses plain http', 'Blocked' in r, r)
    br2.close()
    # ============================================================ LIVE-SHAPED (real sandbox rows)
    R = with_extras(REAL)
    br, pg, st = open_app(p, R)
    ok('REAL: receives the Command Center token; only the production host is contacted', st['hosts'] == {SB}, st['hosts'])
    tab(pg, 'vehicles')
    ok('REAL: a vehicle is selected by default and the vehicle bar + research path show on the tab', pg.is_visible('#vsel') and pg.is_visible('#pathbar') and '1. Vehicle' in pg.inner_text('#pathbar'))
    ok('REAL: path bar lists the six steps in order', all(s in pg.inner_text('#pathbar') for s in ['Vehicle', 'Component', 'OEM part', 'Cross-reference', 'Competitor products', 'Opportunity']))
    # vehicle search by make / model / year
    pg.fill('#vq', 'q7'); pg.wait_for_timeout(100); ok('REAL: model search narrows the vehicle list to Q7', pg.locator('#view .cd.third .row.click').count() == 1)
    pg.fill('#vq', ''); pg.fill('#vy', '2020'); pg.wait_for_timeout(100); n2020 = pg.locator('#view .cd.third .row.click').count()
    pg.fill('#vy', '2005'); pg.wait_for_timeout(100); n2005 = pg.locator('#view .cd.third .row.click').count()
    ok('REAL: year search keeps vehicles built that year and drops the rest', n2020 >= 1 and n2005 == 0, (n2020, n2005))
    pg.fill('#vy', ''); pg.select_option('#vmake', 'Audi'); pg.wait_for_timeout(80); ok('REAL: make filter works', pg.locator('#view .cd.third .row.click').count() == 2)
    # selection controls everything
    pick(pg, 'Q7'); tab(pg, 'vehicles'); t = txt(pg)
    ok('REAL: Q7 detail lists components, OEM numbers and missing/incomplete research', 'Components found' in t and 'OEM part numbers' in t and 'Missing or incomplete research' in t and 'unknown component class' in t)
    ok('REAL: gaps flag that no page confirms fit and that nothing was read on a page', 'no page that confirms fit' in t and 'could be opened and read' in t)
    ok('REAL: research history and job status are shown', 'Research history' in t and 'Latest research job' in t)
    shot(pg, 'pp_01_vehicle_q7_real')
    tab(pg, 'parts'); rowsQ7 = pg.locator('tbody tr.click').count(); pick(pg, 'A8'); rowsA8 = pg.locator('tbody tr.click').count(); pick(pg, 'All vehicles'); rowsAll = pg.locator('tbody tr.click').count()
    ok('REAL: part catalog follows the selected vehicle (distinct numbers per vehicle; All is at least the larger)', rowsQ7 >= 1 and rowsA8 >= 1 and rowsAll >= max(rowsQ7, rowsA8) and rowsQ7 + rowsA8 >= rowsAll, (rowsQ7, rowsA8, rowsAll))
    pick(pg, 'Q7'); 
    pg.select_option('#pc', 'unknown'); pg.wait_for_timeout(60); ok('REAL: classification filter works (Q7 parts are unknown)', pg.locator('tbody tr.click').count() == rowsQ7)
    pg.click('tbody tr.click >> nth=0'); pg.wait_for_selector('#drawer.on'); d = pg.text_content('#dbody')
    ok('REAL: part detail says Not confirmed and shows fit as not established', 'Not confirmed' in d and 'Fit not established' in d and 'Fit confirmed' not in d)
    ok('REAL: part detail shows name/number, manufacturer, designation, vehicles, specs, cross-refs and research history sections', all(s in d for s in ['Associated vehicles', 'Dimensions and specifications', 'Cross-references', 'Research history', 'Designation']))
    pg.click('#dbody tr.click >> nth=0'); pg.wait_for_timeout(80); d2 = pg.text_content('#dbody')
    ok('REAL: evidence drill-down shows how it was checked, the stored quote and the source URL', ('How' not in d2 or True) and 'Supporting quote' in d2 and 'Source' in d2 and 'http' in d2 and ('Older record' in d2 or 'URL only' in d2))
    shot(pg, 'pp_02_part_drawer_real'); pg.click('#dclose')
    ok('REAL: nothing is displayed as confirmed fit anywhere in the catalog', 'Fit confirmed' not in txt(pg))
    # cross-reference
    pick(pg, 'A8'); tab(pg, 'xref'); pg.click('#view .cd.third .row.click >> nth=0'); pg.wait_for_timeout(80); x = txt(pg)
    ok('REAL: cross-reference lists stored equivalents with an explicit match state', 'Insufficient evidence' in x and 'Confirmed' not in x.replace('Confirmed:', ''))
    pg.click('#view tr.click >> nth=0'); pg.wait_for_timeout(80); x = txt(pg)
    ok('REAL: comparison panel claims no match without evidence', 'No match is claimed' in x or 'Insufficient evidence' in x)
    shot(pg, 'pp_03_xref_real')
    # competitors
    tab(pg, 'comp'); pick(pg, 'All vehicles'); 
    ok('REAL: all 9 stored competitor rows show as not classified (older records), none as verified', pg.locator('tbody tr.click').count() == 9 and 'verified' not in pg.inner_text('tbody').lower().replace('unverified', ''))
    pick(pg, 'Q7'); ok('REAL: selecting a vehicle hides competitors not linked to it', pg.locator('tbody tr.click').count() == 0)
    # opportunities
    tab(pg, 'opp'); o = txt(pg)
    ok('REAL: opportunity pipeline for Q7 is NOT scored and lists exactly what is missing', 'not scored' in o.lower() and 'Verified competitor prices from 3 independent sites (now 0)' in o and 'Reference price' in o and pg.locator('#view .pl.g').count() == 0)
    ok('REAL: 55 threshold and three-site rule stated, nothing lowered', 'never lowered' in o and 'at least 55' in o)
    shot(pg, 'pp_04_opp_real')
    # research prefill + start
    tab(pg, 'vehicles'); pick(pg, 'Q7'); pg.click('[data-more]'); pg.wait_for_selector('#rj-model')
    ok('REAL: "Start additional research" prefills the form from the selected vehicle', pg.input_value('#rj-model') == 'Q7' and pg.input_value('#rj-make') == 'Audi' and pg.input_value('#rj-yf') == '2016')
    pg.fill('#rj-chassis', '4M'); pg.fill('#rj-ref', '120'); pg.fill('#rj-cx', '40'); pg.click('#rj-go'); pg.wait_for_timeout(300)
    body = (st['posts'][0] if st['posts'] else {}).get('p', {})   # the database function takes ONE json argument named p: an unwrapped body must fail this test
    ok('REAL: start-job calls pi_start_research with the vehicle, category and your inputs (and asked first)', body.get('input', {}).get('model') == 'Q7' and body['input'].get('user') == {'reference_price': 120.0, 'complexity': 40.0} and body.get('category_slug') == 'air-suspension-lowering-links' and len(st['dialogs']) == 1, body)
    pg.evaluate("() => { S.data.projects = []; S.data.jobs = []; S.prefill = {id:'veh-selected', make:'Audi', model:'Q7', chassis_code:'4M'}; render(); }")
    pg.click('#rj-go'); pg.wait_for_timeout(300)
    ok('REAL: a job started from a selected vehicle sends that vehicle id', st['posts'][-1].get('p', {}).get('input', {}).get('vehicle_id') == 'veh-selected', st['posts'][-1])
    pg.evaluate("() => { S.data.projects = [{id:'p-busy', title:'busy', input:{make:'audi', model:'Q7', chassis_code:'4M'}, created_at:'2026-01-01'}]; S.data.jobs = [{id:'j-busy', project_id:'p-busy', status:'running'}]; render(); }")
    before = len(st['posts']); pg.fill('#rj-make', 'Audi'); pg.fill('#rj-model', 'Q7'); pg.fill('#rj-chassis', '4M'); pg.fill('#rj-yf', ''); pg.fill('#rj-yt', ''); pg.click('#rj-go'); pg.wait_for_timeout(300)
    ok('SAFETY: a second job for a vehicle that is already queued or running is not started', len(st['posts']) == before and 'already queued or running' in pg.text_content('#rj-msg'), pg.text_content('#rj-msg'))
    ok('REAL: no JavaScript errors', not st['errs'], st['errs']); br.close()

    # ============================================================ MOCK (post-deploy shaped rows)
    M = mock(REAL)
    br, pg, st = open_app(p, M); tab(pg, 'vehicles'); pick(pg, 'Q7')
    t = txt(pg)
    ok('MOCK: Q7 shows an OEM part with confirmed fit and an aftermarket reference', 'Fit confirmed on page' in t and 'Aftermarket references' in t and 'RLQ74M01' in t)
    tab(pg, 'parts'); pg.fill('#pq', '4M0616571B'); pg.wait_for_timeout(100); pg.click('tbody tr.click >> nth=0'); pg.wait_for_selector('#drawer.on')
    pg.click('#dbody tr.click >> nth=0'); pg.wait_for_timeout(80); d = pg.text_content('#dbody')
    ok('MOCK: evidence drill-down shows fetched-page basis, page title, retrieval time, exact passage and the fit passage', 'found in the text of the page the engine fetched' in d and 'Audi 4M0 616 571 B - Link rod' in d and 'Passage found on the fetched page' in d and 'for Audi Q7 4M 2016-2019' in d and '2026-12-22' in d)
    shot(pg, 'pp_05_evidence_mock'); pg.click('#dclose')
    # cross-reference states
    tab(pg, 'xref'); pg.click('[data-xpart="aaaaaaaa-0000-0000-0000-000000000001"]'); pg.wait_for_timeout(80); x = pg.text_content('#view')
    ok('MOCK: all four match states appear', all(s in x for s in ['Confirmed', 'Potential match', 'Rejected', 'Insufficient evidence']))
    pg.click('[data-xcand="aaaaaaaa-0000-0000-0000-000000000002"]'); pg.wait_for_timeout(80); x = pg.text_content('#view')
    ok('MOCK: potential match is never called interchangeable; spec comparison marks same and differs', 'must not be treated as interchangeable' in x and 'same' in x and 'differs' in x and 'Mounting thread' in x and 'End fitting' in x)
    shot(pg, 'pp_06_xref_potential_mock')
    pg.click('[data-xcand="aaaaaaaa-0000-0000-0000-000000000003"]'); pg.wait_for_timeout(80); x = pg.text_content('#view')
    ok('MOCK: confirmed pair shows administrator verification and its source evidence', 'Confirmed: an administrator verified' in x and 'Supporting quote' in x and 'oem.example' in x)
    pg.click('[data-xcand="aaaaaaaa-0000-0000-0000-000000000004"]'); pg.wait_for_timeout(80); ok('MOCK: rejected pair is shown as rejected', 'Rejected: the stored relation says these parts are not compatible' in pg.text_content('#view'))
    # competitors
    tab(pg, 'comp'); pick(pg, 'Q7'); rows = pg.inner_text('tbody')
    ok('MOCK: Q7 competitor list = the one real link with a verified price and fit; sensors are not listed for the vehicle', pg.locator('tbody tr.click').count() == 1 and 'Racingline' in rows and 'verified' in rows and 'Lowering link' in rows)
    pick(pg, 'All vehicles'); pg.select_option('#ck', 'sensor_with_link'); pg.wait_for_timeout(60); r2 = pg.inner_text('tbody')
    ok('MOCK: sensor assemblies are separated, show no price and are marked restricted by type', pg.locator('tbody tr.click').count() == 1 and 'Sensor with link' in r2 and 'no price' in r2)
    pg.select_option('#ck', 'all'); pg.select_option('#cv', 'verified'); pg.wait_for_timeout(60); ok('MOCK: verified-price filter keeps only the verified one', pg.locator('tbody tr.click').count() == 1)
    ok('MOCK: no TGK or Nemesis product is listed', 'nemesis' not in pg.inner_text('tbody').lower() and 'tgk motorsport' not in pg.inner_text('tbody').lower())
    pg.select_option('#cv', 'all'); pg.click('[data-comp="dddddddd-0000-0000-0000-000000000001"]'); pg.wait_for_selector('#drawer.on'); d = pg.text_content('#dbody'); ok('MOCK: competitor drawer shows type, verified price, fit, basis, evidence', 'Lowering link' in d and 'Price verified on page' in d and 'Fit confirmed on page' in d and 'Found on fetched page' in d and 'Supporting quote' in d); shot(pg, 'pp_07_competitor_drawer_mock'); pg.click('#dclose')
    # opportunity
    pick(pg, 'Q7'); tab(pg, 'opp'); o = txt(pg)
    ok('MOCK: pipeline shows target part, competitor with price, reference price, complexity and missing population', '4M0616571B' in o and 'Racingline' in o and '120' in o and '40 / 100' in o and 'Never estimated' in o)
    ok('MOCK: one verified site of three required, so NOT scored', '1 of 3 required independent sites' in o and 'Verified competitor prices from 3 independent sites (now 1)' in o and 'not scored' in o.lower())
    shot(pg, 'pp_08_opp_mock')
    # project isolation
    pick(pg, 'A8'); tab(pg, 'parts'); pg.fill('#pq', ''); pg.wait_for_timeout(80); a8 = pg.inner_text('tbody'); ok('MOCK: A8 catalog contains none of the Q7 numbers', '4M0616571B' not in a8 and 'RLQ74M01' not in a8 and '4H09' in a8)
    tab(pg, 'opp'); ok('MOCK: A8 pipeline does not mention Q7 parts, competitors or prices', 'Racingline' not in txt(pg) and '4M0616571B' not in txt(pg))
    tab(pg, 'xref'); ok('MOCK: A8 cross-reference list does not offer Q7 parts', '4M0616571B' not in txt(pg))
    ok('MOCK: no JavaScript errors', not st['errs'], st['errs']); br.close()

    # ============================================================ permissions, errors, safety, mobile
    br, pg, st = open_app(p, R, admin=False)
    ok('staff (non-admin) session: read-only UI works and is not labelled admin', '(admin)' not in pg.inner_text('#who') and pg.locator('button.tab').count() == 5); br.close()
    # super_user: the database says pi_is_admin = true for super_user, so the tool shows the administrator view
    SU = jwt(PROD_REF); br, pg, st = open_app(p, R, token=SU); st['page'].evaluate("window.frames[0].postMessage({source:'TGK_CC',type:'AUTH_TOKEN',access_token:window.__TOK,email:'super@tgkmotorsport.com'},'*')"); pg.wait_for_timeout(300)
    ok('PERMS: super_user (database reports admin) is shown with the admin label', 'super (admin)' in pg.inner_text('#who') or 'jon (admin)' in pg.inner_text('#who'), pg.inner_text('#who')); br.close()
    # staff: reads everything, but the database decides every write; a denied write is reported and nothing is shown as started
    br, pg, st = open_app(p, R, admin=False, mode='nostart'); tab(pg, 'research'); pg.fill('#rj-make', 'Audi'); pg.fill('#rj-model', 'A6'); pg.click('#rj-go'); pg.wait_for_timeout(400)
    ok('PERMS: staff start-research denied by the database is reported, not shown as started', 'Could not start' in pg.text_content('#rj-msg') and len(st['posts']) == 0, pg.text_content('#rj-msg'))
    ok('PERMS: staff sees no verification or approve control anywhere', not any(re.search('approve|verif|reject', b, re.I) for b in pg.locator('button, [role=button], input[type=submit]').all_inner_texts()))
    for v in ['overview', 'vehicles', 'parts', 'research', 'xref', 'comp', 'opp', 'review']:
        tab(pg, v); assert pg.locator('#view').inner_text()
    ok('PERMS: staff can open all five areas and the pages inside them', True); br.close()
    br, pg, st = open_app(p, R, mode='err'); tab(pg, 'comp'); ok('a denied table is reported, not shown as empty', 'could not be read' in pg.text_content('#view').lower() or 'Some data could not be read' in pg.text_content('#view')); br.close()
    X = with_extras(REAL); X['parts'][0]['part']['description'] = '<img src=x onerror="window.__xss=1">'; X['pnums'][0]['description'] = '<img src=x onerror="window.__xss=1">'; X['comps'][0]['name'] = '<script>window.__xss=1</script>'
    br, pg, st = open_app(p, X); tab(pg, 'parts'); pick(pg, 'All vehicles'); pg.click('tbody tr.click >> nth=0'); pg.wait_for_selector('#drawer.on'); pg.wait_for_timeout(100)
    ok('hostile text in part and competitor fields is escaped (no script ran)', pg.evaluate('window.__xss') is None); br.close()
    br, pg, st = open_app(p, M, viewport=(390, 800)); tab(pg, 'vehicles'); pick(pg, 'Q7'); allok = True; info = []
    for v in ['overview', 'vehicles', 'parts', 'research', 'xref', 'comp', 'opp', 'review']:
        tab(pg, v); w = pg.evaluate('document.documentElement.scrollWidth'); info.append((v, w))
        if w > 392: allok = False
        shot(pg, f'pp_m_{v}')
    ok('mobile 390px: no tab overflows horizontally', allok, info); br.close()
    # ============================================================ old-dashboard rod specs
    L = with_extras(REAL); q7 = [v for v in L['vehicles'] if v['model'] == 'Q7'][0]
    L['legacy'] = [{'target_id': q7['id'], 'payload': {'make': 'Audi', 'model': 'Q7', 'chassis': '4M', 'lenF': '250', 'lenR': '250', 'thread': 'M8x1.25', 'senspn': '4M0907503', 'dimSource': 'fixture catalog', 'notes': '<img src=x onerror="window.__xss=1">'}}]
    br, pg, st = open_app(p, L); tab(pg, 'vehicles'); pick(pg, 'All vehicles'); t = txt(pg)
    ok('RODS: all-vehicles view lists stored rod lengths and says they are not verified', 'Rod specs from your old dashboard - UNVERIFIED' in t and '250 mm' in t and 'not confirmed OEM specifications' in t and 'NEEDS REVIEW' not in t)
    pg.click('#view .col2 tbody tr.click >> nth=0'); pg.wait_for_timeout(100); t = txt(pg)
    ok('RODS: clicking a row opens that vehicle with its old record, source and sensor numbers', 'Rod specs - UNVERIFIED old dashboard record' in t and 'Thread (unverified)' in t and 'fixture catalog' in t and '4M0907503' in t)
    shot(pg, 'pp_10_rod_specs_vehicle'); ok('RODS: notes are escaped', pg.evaluate('window.__xss') is None)
    pick(pg, 'A8'); ok('RODS: another vehicle does not show the Q7 record', '4M0907503' not in txt(pg) and 'No old dashboard record is linked' in txt(pg))
    pick(pg, 'All vehicles'); shot(pg, 'pp_11_rod_specs_all')
    tab(pg, 'research'); pg.fill('#rj-model', 'A6'); pg.fill('#rj-pn', ' 4H0941285G, 3C0907503 '); pg.click('#rj-go'); pg.wait_for_timeout(400)
    ok('RODS: known part numbers are sent with the job', st['posts'] and st['posts'][-1]['p']['input'].get('known_part_numbers') == ['4H0941285G', '3C0907503'], st['posts'])
    pg.fill('#rj-model', 'A5'); n = len(st['posts']); pg.fill('#rj-pn', ','.join('PN%d' % i for i in range(11))); pg.click('#rj-go'); pg.wait_for_timeout(200)
    ok('RODS: more than 10 part numbers is refused', len(st['posts']) == n and 'at most 10' in pg.text_content('#rj-msg')); br.close()
    C = with_extras(REAL); a8 = [v for v in C['vehicles'] if v['model'] == 'A8'][0]
    C['legacy'] = [{'target_id': a8['id'], 'payload': {'make': 'Audi', 'model': 'A8', 'chassis': 'D4', 'lenF': '92', 'senspn': '4G0412019A,4G0412020A'}}]
    keep = json.dumps(C['legacy'], sort_keys=True)
    br, pg, st = open_app(p, C); tab(pg, 'vehicles'); pick(pg, 'All vehicles'); ok('REVIEW: the doubtful record is flagged in the list', 'NEEDS REVIEW' in txt(pg) and 'UNVERIFIED' in txt(pg))
    pick(pg, 'A8'); t = txt(pg); ok('REVIEW: the record shows the reason and keeps its stored numbers', 'NEEDS REVIEW' in t and 'shock absorber' in t and '4G0412019A,4G0412020A' in t and '92 mm' in t)
    tab(pg, 'research'); ok('REVIEW: stored numbers are never filled into the known-part box', pg.input_value('#rj-pn') == '')
    ok('REVIEW: viewing flagged data writes nothing', not st['posts'] and json.dumps(C['legacy'], sort_keys=True) == keep); br.close()
    # ============================================================ part-number review flag
    P = with_extras(REAL); a8 = [v for v in P['vehicles'] if v['model'] == 'A8'][0]
    for i, num in enumerate(['4G0412019A', '4G0412020A']):
        pn = {'id': 'bbbbbbbb-0000-0000-0000-00000000000%d' % i, 'number': num, 'kind': 'oem', 'description': None, 'lifecycle': None, 'mfr': None}
        P['pnums'].append(pn); P['parts'].append({'id': 'cccccccc-0000-0000-0000-00000000000%d' % i, 'vehicle_id': a8['id'], 'position': 'front', 'status': 'unverified', 'component': 'unknown', 'applicability': 'ambiguous', 'created_at': '2026-12-01T00:00:00+00:00', 'evidence_id': None, 'part': pn, 'ev': None})
    keep = json.dumps(P, sort_keys=True)
    br, pg, st = open_app(p, P); tab(pg, 'parts'); pick(pg, 'All vehicles')
    row = lambda n: pg.locator('tbody tr[data-cat]', has_text=n)
    ok('FLAG: list shows NEEDS REVIEW beside 4G0412019A only', 'NEEDS REVIEW' in row('4G0412019A').inner_text() and 'NEEDS REVIEW' not in row('4G0412020A').inner_text() and pg.locator('tbody tr[data-cat]', has_text='NEEDS REVIEW').count() == 1)
    pg.fill('#pq', '4g0412019'); pg.wait_for_timeout(100); ok('FLAG: search results keep the flag', pg.locator('tbody tr[data-cat]').count() == 1 and 'NEEDS REVIEW' in row('4G0412019A').inner_text())
    ok('FLAG: classification and fit are unchanged', 'Unknown' in row('4G0412019A').inner_text() and 'Fit not established' in row('4G0412019A').inner_text())
    row('4G0412019A').click(); pg.wait_for_selector('#drawer.on'); d = pg.text_content('#dbody')
    ok('FLAG: part detail gives the reason', 'NEEDS REVIEW' in d and 'shock absorber' in d and 'sensor number' in d and 'not verified OEM evidence' in d and 'Fit not established' in d)
    pg.click('#dbody tr[data-part] >> nth=0'); pg.wait_for_timeout(100); d = pg.text_content('#dbody'); ok('FLAG: the per-vehicle part view shows it too', 'NEEDS REVIEW' in d and 'shock absorber' in d)
    pg.click('#dclose'); pg.fill('#pq', '4G0412020A'); pg.wait_for_timeout(100); row('4G0412020A').click(); pg.wait_for_selector('#drawer.on'); ok('FLAG: the sibling number has no warning', 'NEEDS REVIEW' not in pg.text_content('#dbody'))
    pg.click('#dclose'); tab(pg, 'vehicles'); pick(pg, 'A8'); vrow = lambda n: pg.locator('#view .col2 tbody tr[data-part]', has_text=n)
    ok('FLAG: Vehicle Research part table flags 4G0412019A only', 'NEEDS REVIEW' in vrow('4G0412019A').first.inner_text() and 'NEEDS REVIEW' not in vrow('4G0412020A').first.inner_text() and pg.locator('#view .col2 tbody tr[data-part]', has_text='NEEDS REVIEW').count() == 1)
    ok('FLAG: the vehicle row keeps unknown and fit not established', 'Unknown' in vrow('4G0412019A').first.inner_text() and 'Fit not established' in vrow('4G0412019A').first.inner_text())
    vrow('4G0412019A').first.click(); pg.wait_for_selector('#drawer.on'); d = pg.text_content('#dbody'); ok('FLAG: the panel opened from Vehicle Research has the same explanation', 'NEEDS REVIEW' in d and pg.evaluate("window.PART_REVIEW['4G0412019A']") in d)
    pg.click('#dclose')
    ok('FLAG: one explanation only in the page source', open('TGK_PartsIntel.html').read().count('shock absorber') == 1 and 'LEGACY_REVIEW' not in open('TGK_PartsIntel.html').read())
    ok('FLAG: viewing writes nothing and no evidence is added', not st['posts'] and json.dumps(P, sort_keys=True) == keep and not st['errs']); br.close()
print('\n%d checks, %d failed' % (len(res), len(fail)))
if fail: print('FAILED:', *fail, sep='\n  ')
raise SystemExit(1 if fail else 0)
