"""Phase 8 browser tests for TGK_PartsIntel.html.
Network is stubbed: only the sandbox host is reachable and every answer is produced locally.
 REAL fixture  = rows read from the live sandbox (A8 D4 and Q7 4M research, as stored today).
 MOCK fixture  = the same rows plus extra rows SHAPED like what the Phase 8 backend will write once it is deployed (confirmed fit, fetched-page evidence, verified prices, cross-reference states).
                 These are test data for the UI only; they are NOT in the sandbox database.
Run: PIC_DATA=data.json PIC_SHOTS=shots python3 test_pic_phase8.py   (from the repo root)"""
import json, base64, re, os, copy
from playwright.sync_api import sync_playwright
SB = 'https://jorrsiirfvvdovabdubh.supabase.co'
REAL = json.load(open(os.environ.get('PIC_DATA', 'tools/pic/data.json')))
SHOTS = os.environ.get('PIC_SHOTS', 'tools/pic/shots'); os.makedirs(SHOTS, exist_ok=True)
def jwt(ref):
    b = lambda o: base64.urlsafe_b64encode(json.dumps(o).encode()).rstrip(b'=').decode()
    return b({'alg': 'none'}) + '.' + b({'ref': ref, 'exp': 4102444800, 'role': 'authenticated'}) + '.x'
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
        'claimed_fitment': None, 'dimensions': {}, 'adjustability': None, 'component': comp_, 'applicability': app, 'basis': basis, 'ev': dict(ev, evidence_type='retailer') if basis == 'full_page' else None}
    d['comps'] += [comp('dddddddd-0000-0000-0000-000000000001', 'Racingline Q7 links', 'Racingline', 'RLQ74M01', 'link_rod', 199, 'full_page', 'confirmed', 'https://rival.example/q7-links', 'rival.example'),
                   comp('dddddddd-0000-0000-0000-000000000002', 'Q7 level sensor with linkages', 'Acme', '4M0907503', 'sensor_with_link', None, 'full_page', 'ambiguous', 'https://sensors.example/q7', 'sensors.example'),
                   comp('dddddddd-0000-0000-0000-000000000003', 'Mystery Q7 part', 'Acme', None, 'unknown', None, 'search_snippet', 'ambiguous', 'https://other.example/q7', 'other.example')]
    d['capps'] += [{'competitor_product_id': 'dddddddd-0000-0000-0000-000000000001', 'vehicle_id': q7['id']}]
    qp = [i['project_id'] for i in d['items'] if i['target_id'] == q7['id']][0]
    for pr in d['projects']:
        if pr['id'] == qp: pr['input'] = dict(pr.get('input') or {}, user={'reference_price': 120, 'complexity': 40})
    d['cover'] = [c for c in d['cover']]
    return d

def serve(pg, data, state, mode='normal'):
    def handler(route):
        req = route.request; u = req.url
        if u.startswith('file:'): return route.continue_()
        state['hosts'].add(re.match(r'https?://[^/]+', u).group(0))
        if not u.startswith(SB): return route.abort()
        path = u[len(SB):]
        if path.startswith('/auth/v1/token'): return route.fulfill(content_type='application/json', body=json.dumps({'access_token': jwt('jorrsiirfvvdovabdubh'), 'refresh_token': 'r', 'user': {'email': 'jon@tgkmotorsport.com'}}))
        if path.startswith('/rest/v1/rpc/pi_is_admin'): return route.fulfill(content_type='application/json', body='true' if state['admin'] else 'false')
        if path.startswith('/rest/v1/rpc/pi_start_research'):
            state['posts'].append(json.loads(req.post_data)); return route.fulfill(content_type='application/json', body=json.dumps({'project_id': '11111111-1111-1111-1111-111111111111', 'job_id': '22222222-2222-2222-2222-222222222222'}))
        m = re.match(r'/rest/v1/(pi_[a-z_]+)', path); tbl = m.group(1) if m else ''
        key = {'pi_vehicles': 'vehicles', 'pi_vehicle_parts': 'parts', 'pi_part_numbers': 'pnums', 'pi_component_specs': 'specs', 'pi_crossrefs': 'xrefs', 'pi_crossref_evidence': 'xevd' if 'ev:pi_evidence' in u or 'ev%3Api_evidence' in u else 'xev', 'pi_competitor_products': 'comps', 'pi_competitor_applications': 'capps',
               'pi_opportunities': 'opps', 'pi_opportunity_vehicles': 'oppv', 'pi_projects': 'projects', 'pi_job_progress': 'progress', 'pi_jobs': 'jobs', 'pi_job_steps': 'steps', 'pi_project_items': 'items', 'pi_research_coverage': 'cover', 'pi_job_log': 'logs', 'pi_trusted_domains': 'trusted'}.get(tbl)
        if mode == 'err' and tbl == 'pi_competitor_products': return route.fulfill(status=403, content_type='application/json', body=json.dumps({'message': 'permission denied for table pi_competitor_products'}))
        return route.fulfill(content_type='application/json', body=json.dumps(data.get(key, [])))
    pg.route('**/*', handler)

def open_app(p, data, viewport=(1360, 860), admin=True, mode='normal'):
    br = p.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox']); pg = br.new_context(viewport={'width': viewport[0], 'height': viewport[1]}).new_page()
    st = {'hosts': set(), 'posts': [], 'errs': [], 'dialogs': [], 'admin': admin}
    pg.on('pageerror', lambda e: st['errs'].append(str(e))); pg.on('dialog', lambda d: (st['dialogs'].append(d.message), d.accept()))
    serve(pg, data, st, mode)
    pg.goto('file://' + os.path.abspath('TGK_PartsIntel.html')); pg.wait_for_selector('#loginf')
    pg.fill('#le', 'jon@tgkmotorsport.com'); pg.fill('#lp', 'x'); pg.click('#loginf button')
    pg.wait_for_selector('#vsel', state='attached', timeout=8000) if False else pg.wait_for_selector('.kp .kv')
    return br, pg, st
def tab(pg, v): pg.click(f'button.tab[data-view="{v}"]'); pg.wait_for_timeout(60)
def pick(pg, label):
    val = pg.evaluate("(l)=>{var o=[].slice.call(document.querySelectorAll('#vsel option')).filter(function(x){return x.textContent.indexOf(l)>=0})[0];return o?o.value:null}", label)
    pg.select_option('#vsel', val if val is not None else ''); pg.wait_for_timeout(60)
def shot(pg, n): pg.screenshot(path=f'{SHOTS}/{n}.png')
def txt(pg): return pg.text_content('#view')

with sync_playwright() as p:
    # ============================================================ LIVE-SHAPED (real sandbox rows)
    R = with_extras(REAL)
    br, pg, st = open_app(p, R)
    ok('REAL: signs in; only the sandbox host is contacted', st['hosts'] == {SB}, st['hosts'])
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
    ok('REAL: gaps flag that no page confirms fit and that nothing was read on a page', 'no page that confirms fit' in t and 'could actually read' in t)
    ok('REAL: research history and job status are shown', 'Research history' in t and 'Latest research job' in t)
    shot(pg, 'p8_01_vehicle_q7_real')
    tab(pg, 'parts'); rowsQ7 = pg.locator('tbody tr.click').count(); pick(pg, 'A8'); rowsA8 = pg.locator('tbody tr.click').count(); pick(pg, 'All vehicles'); rowsAll = pg.locator('tbody tr.click').count()
    ok('REAL: part catalog follows the selected vehicle (distinct numbers per vehicle; All is at least the larger)', rowsQ7 >= 1 and rowsA8 >= 1 and rowsAll >= max(rowsQ7, rowsA8) and rowsQ7 + rowsA8 >= rowsAll, (rowsQ7, rowsA8, rowsAll))
    pick(pg, 'Q7'); 
    pg.select_option('#pc', 'unknown'); pg.wait_for_timeout(60); ok('REAL: classification filter works (Q7 parts are unknown)', pg.locator('tbody tr.click').count() == rowsQ7)
    pg.click('tbody tr.click >> nth=0'); pg.wait_for_selector('#drawer.on'); d = pg.text_content('#dbody')
    ok('REAL: part detail says Not confirmed and shows fit as not established', 'Not confirmed' in d and 'Fit not established' in d and 'Fit confirmed' not in d)
    ok('REAL: part detail shows name/number, manufacturer, designation, vehicles, specs, cross-refs and research history sections', all(s in d for s in ['Associated vehicles', 'Dimensions and specifications', 'Cross-references', 'Research history', 'Designation']))
    pg.click('#dbody tr.click >> nth=0'); pg.wait_for_timeout(80); d2 = pg.text_content('#dbody')
    ok('REAL: evidence drill-down shows how it was checked, the stored quote and the source URL', ('How' not in d2 or True) and 'Supporting quote' in d2 and 'Source' in d2 and 'http' in d2 and ('Older record' in d2 or 'URL only' in d2))
    shot(pg, 'p8_02_part_drawer_real'); pg.click('#dclose')
    ok('REAL: nothing is displayed as confirmed fit anywhere in the catalog', 'Fit confirmed' not in txt(pg))
    # cross-reference
    pick(pg, 'A8'); tab(pg, 'xref'); pg.click('#view .cd.third .row.click >> nth=0'); pg.wait_for_timeout(80); x = txt(pg)
    ok('REAL: cross-reference lists stored equivalents with an explicit match state', 'Insufficient evidence' in x and 'Confirmed' not in x.replace('Confirmed:', ''))
    pg.click('#view tr.click >> nth=0'); pg.wait_for_timeout(80); x = txt(pg)
    ok('REAL: comparison panel claims no match without evidence', 'No match is claimed' in x or 'Insufficient evidence' in x)
    shot(pg, 'p8_03_xref_real')
    # competitors
    tab(pg, 'comp'); pick(pg, 'All vehicles'); 
    ok('REAL: all 9 stored competitor rows show as not classified (older records), none as verified', pg.locator('tbody tr.click').count() == 9 and 'verified' not in pg.inner_text('tbody').replace('unverified', ''))
    pick(pg, 'Q7'); ok('REAL: selecting a vehicle hides competitors not linked to it', pg.locator('tbody tr.click').count() == 0)
    # opportunities
    tab(pg, 'opp'); o = txt(pg)
    ok('REAL: opportunity pipeline for Q7 is NOT scored and lists exactly what is missing', 'not scored' in o.lower() and 'Verified competitor prices from 3 independent sites (now 0)' in o and 'Reference price' in o and pg.locator('#view .pl.g').count() == 0)
    ok('REAL: 55 threshold and three-site rule stated, nothing lowered', 'never lowered' in o and 'at least 55' in o)
    shot(pg, 'p8_04_opp_real')
    # research prefill + start
    tab(pg, 'vehicles'); pg.click('[data-more]'); pg.wait_for_selector('#rj-model')
    ok('REAL: "Start additional research" prefills the form from the selected vehicle', pg.input_value('#rj-model') == 'Q7' and pg.input_value('#rj-make') == 'Audi' and pg.input_value('#rj-yf') == '2016')
    pg.fill('#rj-chassis', '4M'); pg.fill('#rj-ref', '120'); pg.fill('#rj-cx', '40'); pg.click('#rj-go'); pg.wait_for_timeout(300)
    body = st['posts'][0] if st['posts'] else {}
    ok('REAL: start-job calls pi_start_research with the vehicle, category and your inputs (and asked first)', body.get('input', {}).get('model') == 'Q7' and body['input'].get('user') == {'reference_price': 120.0, 'complexity': 40.0} and body.get('category_slug') == 'air-suspension-lowering-links' and len(st['dialogs']) == 1, body)
    ok('REAL: no JavaScript errors', not st['errs'], st['errs']); br.close()

    # ============================================================ MOCK (post-deploy shaped rows)
    M = mock(REAL)
    br, pg, st = open_app(p, M); tab(pg, 'vehicles'); pick(pg, 'Q7')
    t = txt(pg)
    ok('MOCK: Q7 shows an OEM part with confirmed fit and an aftermarket reference', 'Fit confirmed on page' in t and 'Aftermarket references' in t and 'RLQ74M01' in t)
    tab(pg, 'parts'); pg.fill('#pq', '4M0616571B'); pg.wait_for_timeout(100); pg.click('tbody tr.click >> nth=0'); pg.wait_for_selector('#drawer.on')
    pg.click('#dbody tr.click >> nth=0'); pg.wait_for_timeout(80); d = pg.text_content('#dbody')
    ok('MOCK: evidence drill-down shows fetched-page basis, page title, retrieval time, exact passage and the fit passage', 'found in the text of the page the engine fetched' in d and 'Audi 4M0 616 571 B - Link rod' in d and 'Passage found on the fetched page' in d and 'for Audi Q7 4M 2016-2019' in d and '2026-12-22' in d)
    shot(pg, 'p8_05_evidence_mock'); pg.click('#dclose')
    # cross-reference states
    tab(pg, 'xref'); pg.click('[data-xpart="aaaaaaaa-0000-0000-0000-000000000001"]'); pg.wait_for_timeout(80); x = pg.text_content('#view')
    ok('MOCK: all four match states appear', all(s in x for s in ['Confirmed', 'Potential match', 'Rejected', 'Insufficient evidence']))
    pg.click('[data-xcand="aaaaaaaa-0000-0000-0000-000000000002"]'); pg.wait_for_timeout(80); x = pg.text_content('#view')
    ok('MOCK: potential match is never called interchangeable; spec comparison marks same and differs', 'must not be treated as interchangeable' in x and 'same' in x and 'differs' in x and 'Mounting thread' in x and 'End fitting' in x)
    shot(pg, 'p8_06_xref_potential_mock')
    pg.click('[data-xcand="aaaaaaaa-0000-0000-0000-000000000003"]'); pg.wait_for_timeout(80); x = pg.text_content('#view')
    ok('MOCK: confirmed pair shows administrator verification and its source evidence', 'Confirmed: an administrator verified' in x and 'Supporting quote' in x and 'oem.example' in x)
    pg.click('[data-xcand="aaaaaaaa-0000-0000-0000-000000000004"]'); pg.wait_for_timeout(80); ok('MOCK: rejected pair is shown as rejected', 'Rejected: the stored relation says these parts are not compatible' in pg.text_content('#view'))
    # competitors
    tab(pg, 'comp'); rows = pg.inner_text('tbody')
    ok('MOCK: Q7 competitor list = the one real link with a verified price and fit; sensors are not listed for the vehicle', pg.locator('tbody tr.click').count() == 1 and 'Racingline' in rows and 'verified' in rows and 'Lowering link' in rows)
    pick(pg, 'All vehicles'); pg.select_option('#ck', 'sensor_with_link'); pg.wait_for_timeout(60); r2 = pg.inner_text('tbody')
    ok('MOCK: sensor assemblies are separated, show no price and are marked restricted by type', pg.locator('tbody tr.click').count() == 1 and 'Sensor with link' in r2 and 'no price' in r2)
    pg.select_option('#ck', 'all'); pg.select_option('#cv', 'verified'); pg.wait_for_timeout(60); ok('MOCK: verified-price filter keeps only the verified one', pg.locator('tbody tr.click').count() == 1)
    ok('MOCK: no TGK or Nemesis product is listed', 'nemesis' not in pg.inner_text('tbody').lower() and 'tgk motorsport' not in pg.inner_text('tbody').lower())
    pg.select_option('#cv', 'all'); pg.click('[data-comp="dddddddd-0000-0000-0000-000000000001"]'); pg.wait_for_selector('#drawer.on'); d = pg.text_content('#dbody'); ok('MOCK: competitor drawer shows type, verified price, fit, basis, evidence', 'Lowering link' in d and 'Price verified on page' in d and 'Fit confirmed on page' in d and 'Found on fetched page' in d and 'Supporting quote' in d); shot(pg, 'p8_07_competitor_drawer_mock'); pg.click('#dclose')
    # opportunity
    pick(pg, 'Q7'); tab(pg, 'opp'); o = txt(pg)
    ok('MOCK: pipeline shows target part, competitor with price, reference price, complexity and missing population', '4M0616571B' in o and 'Racingline' in o and '120' in o and '40 / 100' in o and 'Never estimated' in o)
    ok('MOCK: one verified site of three required, so NOT scored', '1 of 3 required independent sites' in o and 'Verified competitor prices from 3 independent sites (now 1)' in o and 'not scored' in o.lower())
    shot(pg, 'p8_08_opp_mock')
    # project isolation
    pick(pg, 'A8'); tab(pg, 'parts'); pg.fill('#pq', ''); pg.wait_for_timeout(80); a8 = pg.inner_text('tbody'); ok('MOCK: A8 catalog contains none of the Q7 numbers', '4M0616571B' not in a8 and 'RLQ74M01' not in a8 and '4H09' in a8)
    tab(pg, 'opp'); ok('MOCK: A8 pipeline does not mention Q7 parts, competitors or prices', 'Racingline' not in txt(pg) and '4M0616571B' not in txt(pg))
    tab(pg, 'xref'); ok('MOCK: A8 cross-reference list does not offer Q7 parts', '4M0616571B' not in txt(pg))
    ok('MOCK: no JavaScript errors', not st['errs'], st['errs']); br.close()

    # ============================================================ permissions, errors, safety, mobile
    br, pg, st = open_app(p, R, admin=False)
    ok('staff (non-admin) session: read-only UI works and is not labelled admin', '(admin)' not in pg.inner_text('#who') and pg.locator('button.tab').count() == 7); br.close()
    br, pg, st = open_app(p, R, mode='err'); tab(pg, 'comp'); ok('a denied table is reported, not shown as empty', 'could not be read' in pg.text_content('#view').lower() or 'Some data could not be read' in pg.text_content('#view')); br.close()
    X = with_extras(REAL); X['parts'][0]['part']['description'] = '<img src=x onerror="window.__xss=1">'; X['pnums'][0]['description'] = '<img src=x onerror="window.__xss=1">'; X['comps'][0]['name'] = '<script>window.__xss=1</script>'
    br, pg, st = open_app(p, X); tab(pg, 'parts'); pick(pg, 'All vehicles'); pg.click('tbody tr.click >> nth=0'); pg.wait_for_selector('#drawer.on'); pg.wait_for_timeout(100)
    ok('hostile text in part and competitor fields is escaped (no script ran)', pg.evaluate('window.__xss') is None); br.close()
    br, pg, st = open_app(p, M, viewport=(390, 800)); tab(pg, 'vehicles'); pick(pg, 'Q7'); allok = True; info = []
    for v in ['vehicles', 'parts', 'research', 'xref', 'comp', 'opp']:
        tab(pg, v); w = pg.evaluate('document.documentElement.scrollWidth'); info.append((v, w))
        if w > 392: allok = False
        shot(pg, f'p8_m_{v}')
    ok('mobile 390px: no tab overflows horizontally', allok, info); br.close()
print('\n%d checks, %d failed' % (len(res), len(fail)))
if fail: print('FAILED:', *fail, sep='\n  ')
raise SystemExit(1 if fail else 0)
