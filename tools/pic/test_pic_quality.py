"""Browser tests for the measurement workflow and known-part-number results (v1.2.0). Same stubs as test_pic_prod.py: no real network.
Run: PIC_DATA=tools/pic/data.json PIC_SHOTS=shots python3 tools/pic/test_pic_quality.py   (from the repo root)"""
src = open('tools/pic/test_pic_prod.py').read().split('\nwith sync_playwright() as p:')[0]
exec(src)
REC = '99999999-0000-0000-0000-000000000001'
def fixtures():
    d = with_extras(REAL); v = d['vehicles'][0]
    d['legacy'] = [{'id': REC, 'target_id': v['id'], 'payload': {'make': v['make'], 'model': v['model'], 'lenF': 95, 'lenR': 110, 'thread': 'M6x1', 'senspn': '4G0412019A,4H0941285G', 'dimSource': 'forum'}}]
    d['meas'] = []
    note = lambda tier, on, url, des: {'url': url, 'domain': url.split('/')[2], 'tier': tier, 'quote': 'Level sensor 4H0941285G <b>x</b>', 'quote_on_page': on, 'designation': des, 'about': None, 'applications': ['Audi A8 2011'] if on else [], 'dimensions': {}, 'related_numbers': [], 'fit': 'ambiguous', 'fit_reason': ''}
    pid, jid = '11111111-0000-0000-0000-00000000000a', '22222222-0000-0000-0000-00000000000a'
    d['projects'].insert(0, {'id': pid, 'title': 'Lookup test', 'research_type': 'vehicle', 'input': {}, 'depth': 'quick', 'status': 'completed', 'created_at': '2026-12-22T14:00:00+00:00'})
    d['jobs'].insert(0, {'id': jid, 'project_id': pid, 'status': 'completed', 'created_at': '2026-12-22T14:00:00+00:00'})
    d['steps'].insert(0, {'id': 's-look', 'job_id': jid, 'seq': 1, 'kind': 'part_lookup', 'status': 'completed', 'outcome': 'unverified', 'output': {'number': '4H0941285G', 'searched_as': ['4H0941285G', '4H0 941 285 G'], 'not_established': ['No page that was read states any dimension.'],
        'lookup': [note('authorized_distributor', True, 'https://parts.example-dealer.com/x', 'Level sensor'), note('search_lead', False, 'https://lead.example/y', None)]}})
    d['items'].insert(0, {'project_id': pid, 'target_type': 'vehicle', 'target_id': v['id'], 'role': 'target'})
    return d, v
def open_vehicle(p, d, v, **kw):
    br, pg, st = open_app(p, d, **kw); tab(pg, 'vehicles'); pg.click(f'.row[data-veh="{v["id"]}"]'); pg.wait_for_timeout(100); return br, pg, st
with sync_playwright() as p:
    d, v = fixtures(); before = json.dumps(d['legacy'])
    br, pg, st = open_vehicle(p, d, v)
    mc = pg.locator('.cd', has=pg.locator('.ch', has_text='Measurements')).last
    t = mc.text_content()
    ok('MEAS: old values are shown, marked UNVERIFIED, with no documented OEM value', '95 mm' in t and '110 mm' in t and 'M6x1' in t and 'UNVERIFIED' in t and 'none documented' in t)
    mc.locator(f'[data-await="{REC}"]').click(); pg.wait_for_timeout(500)
    ok('MEAS: awaiting sends one request row with no value', st['posts'][-1] == {'record_id': REC, 'field': 'length_front_mm', 'event': 'awaiting'}, st['posts'][-1])
    ok('MEAS: the dimension shows AWAITING MEASUREMENT', 'AWAITING MEASUREMENT' in pg.text_content('#view'))
    n = len(st['posts']); pg.click(f'[data-measure="{REC}"]'); pg.wait_for_timeout(150)
    ok('MEAS: nothing is sent without value and name', len(st['posts']) == n and 'Enter the value' in pg.text_content(f'#ms-msg-{REC}'))
    pg.fill(f'#ms-value-{REC}', 'abc'); pg.fill(f'#ms-by-{REC}', 'Jon'); pg.click(f'[data-measure="{REC}"]'); pg.wait_for_timeout(150)
    ok('MEAS: a length that is not a number is refused', len(st['posts']) == n)
    pg.fill(f'#ms-value-{REC}', '96.5 mm'); pg.fill(f'#ms-by-{REC}', 'Jon'); pg.fill(f'#ms-how-{REC}', 'calipers'); pg.click(f'[data-measure="{REC}"]'); pg.wait_for_timeout(500)
    post = st['posts'][-1]
    ok('MEAS: the measurement carries value, person, date and method', post.get('value_num') == 96.5 and post.get('measured_by') == 'Jon' and post.get('measured_on') and post.get('method') == 'calipers' and 'entered_by' not in post, post)
    t = pg.text_content('#view')
    ok('MEAS: measured value, difference and history appear', 'MEASURED' in t and '96.5 mm' in t and '+1.5 mm' in t and 'Marked awaiting' in t)
    ok('MEAS: the old value stays visible beside it', '95 mm' in t and json.dumps(d['legacy']) == before)
    ok('MEAS: a measurement is never called verified', 'MEASURED' in t and 'Verified (measured)' not in t)
    ok('MEAS: no other table was written to', not st.get('writes'), st.get('writes'))
    pg.locator('.cd', has=pg.locator('.ch', has_text='Measurements')).last.screenshot(path=f'{SHOTS}/q_measurements.png')
    pg.evaluate("S.sel.veh=''; render()"); pg.wait_for_timeout(100)
    ok('MEAS: the all-vehicles list shows the measured count', '1 MEASURED' in pg.text_content('#view'))
    tab(pg, 'research'); pg.evaluate("S.sel.veh=''; S.sel.job='11111111-0000-0000-0000-00000000000a'; render()"); pg.wait_for_timeout(100)
    t = pg.text_content('#view')
    ok('LOOKUP: sources are labelled by type', 'Authorized distributor' in t and 'Unverified lead' in t)
    ok('LOOKUP: says what is not established and keeps quotes', 'Not established' in t and 'states any dimension' in t and 'Quote not confirmed on the page itself' in t)
    ok('LOOKUP: page text is escaped, not rendered', '<b>x</b>' in t)
    pg.locator('.cd', has=pg.locator('.ch', has_text='Known part number')).last.screenshot(path=f'{SHOTS}/q_lookup.png')
    ok('PAGE: no script errors', not st['errs'], st['errs']); br.close()

    d, v = fixtures(); br, pg, st = open_vehicle(p, d, v, admin=False)
    ok('MEAS: non-admin sees the history area but no entry form', pg.locator('[data-measure]').count() == 0 and 'Only an administrator' in pg.text_content('#view')); br.close()
    d, v = fixtures(); br, pg, st = open_vehicle(p, d, v, mode='measfail'); pg.fill(f'#ms-value-{REC}', '96'); pg.fill(f'#ms-by-{REC}', 'Jon'); pg.click(f'[data-measure="{REC}"]'); pg.wait_for_timeout(400)
    ok('MEAS: a refused save says so and records nothing', 'Could not save' in pg.text_content(f'#ms-msg-{REC}') and not d['meas']); br.close()
    d, v = fixtures(); br, pg, st = open_vehicle(p, d, v, mode='nomeas'); t = pg.text_content('#view')
    ok('MEAS: without the table the controls are hidden and no error is shown', pg.locator('[data-measure]').count() == 0 and 'could not be read' not in t and 'Rod specs' in t); br.close()
with sync_playwright() as p:
    d, v = fixtures()
    s = [x for x in d['steps'] if x['id'] == 's-look'][0]
    base = dict(s['output']['lookup'][0])
    base.update(url='https://www.amazon.com/dp/B0X', domain='amazon.com', tier='independent_catalog', quote='PALPAL-OE PART NO.: 4H0941285G Height sensor', applications=['Compatible with auto cars'], dimensions={'length_mm': 92})
    s['output']['lookup'].append(base)
    br, pg, st = open_app(p, d); tab(pg, 'research'); pg.evaluate("S.sel.veh=''; S.sel.job='11111111-0000-0000-0000-00000000000a'; render()"); pg.wait_for_timeout(150)
    row = pg.locator('tr', has=pg.locator('a', has_text='amazon.com')).first.text_content()
    ok('MARKET: an older Amazon note shows as an unverified lead', 'Unverified lead' in row and 'Independent catalog' not in row, row)
    ok('MARKET: its applications and dimensions are not shown as facts', 'Compatible with auto cars' not in row and 'length_mm' not in row, row)
    ok('MARKET: the link and quote are kept', 'PALPAL-OE' in row and pg.locator('a[href="https://www.amazon.com/dp/B0X"]').count() > 0)
    ok('MARKET: a priced marketplace listing is never a verified price', pg.evaluate("verifiedPrice({price:20,basis:'full_page',url:'https://www.amazon.com/dp/1',ev:{evidence_type:'retailer'}})") is False and pg.evaluate("verifiedPrice({price:20,basis:'full_page',url:'https://shop.example.com/1',ev:{evidence_type:'retailer',extracted:{fields:{price:{status:'verified'}}}}})") is True)
    ok('FIELDS: a price recorded before the separate checks is not verified', pg.evaluate("verifiedPrice({price:20,basis:'full_page',url:'https://shop.example.com/1',ev:{evidence_type:'retailer'}})") is False)
    pg.locator('.cd', has=pg.locator('.ch', has_text='Known part number')).last.screenshot(path=f'{SHOTS}/q_market.png')
    ok('MARKET: no script errors', not st['errs'], st['errs']); br.close()
with sync_playwright() as p:
    d, v = fixtures(); br, pg, st = open_app(p, d)
    def fld(status, quote, reason=None, **kw): return dict(status=status, quote=quote, reason=reason, **kw)
    def show(url, fields, name, price=None, shot=None):
        c = {'id': 'cx', 'name': name, 'url': url, 'component': 'link_rod', 'price': price, 'currency': 'USD' if price else None, 'basis': 'full_page', 'ev': {'evidence_type': 'retailer', 'quote': fields['identity']['quote'], 'confidence': 60, 'extracted': {'basis': 'full_page', 'fields': fields}}}
        pg.evaluate("c => { S.data.comps = [c]; compDetail('cx') }", c); pg.wait_for_timeout(150)
        dr = pg.locator('#drawer')
        if shot: pg.page.set_viewport_size({'width': 1360, 'height': 2200}); pg.wait_for_timeout(150); pg.locator('#drawer').screenshot(path=f'{SHOTS}/{shot}.png')
        return dr.text_content()
    ident = fld('verified', 'TEST DATA Example Cayenne Lowering Links', part_number='EX-100', manufacturer=None, seller='shop.example.com', url='https://shop.example.com/1')
    good = {'identity': ident, 'fitment': fld('verified', 'Fits Porsche Cayenne 958 2011-2017', level='confirmed'), 'price': fld('verified', 'Price $199.00 USD', amount=199, currency='USD', collected_at='2026-12-22T15:00:00Z', url='https://shop.example.com/1')}
    t = show('https://shop.example.com/1', good, 'TEST DATA Example Cayenne Lowering Links', 199, 'f_supported')
    ok('FIELDS: identity, fitment and price each show their own quotation', 'Vehicle fitment' in t and 'Fits Porsche Cayenne 958' in t and '199 USD' in t)
    bad = dict(good, fitment=fld('rejected', 'Fits every Porsche', 'a piece of the quote is not on the page', level=None))
    t = show('https://shop.example.com/1', bad, 'TEST DATA Example Cayenne Lowering Links', 199, 'f_fit_rejected')
    ok('FIELDS: a rejected fitment claim says why', 'Rejected' in t and 'not on the page' in t)
    t = show('https://www.ebay.com/itm/1', good, 'TEST DATA marketplace listing', 20, 'f_market')
    ok('FIELDS: a marketplace listing is a lead, with the accurate message', 'Page accessible - marketplace source, retained as unverified lead.' in t and 'Supported' not in t)
    ok('FIELDS: no script errors', not st['errs'], st['errs']); br.close()
    d, v = fixtures()
    s = [x for x in d['steps'] if x['id'] == 's-look'][0]
    s['output']['not_established'] = ['Nothing below is confirmed: these are leads only.', 'Page accessible - marketplace source, retained as unverified lead (1).', 'Page not accessible (1).']
    d['steps'].insert(1, {'id': 's-comp', 'job_id': s['job_id'], 'seq': 2, 'kind': 'competitor_search', 'status': 'completed', 'outcome': 'completed', 'output': {'rejected': ['TEST DATA'], 'rejected_detail': [{'reason': 'part number EX-100B is missing from the product quotation or does not match it exactly', 'source_url': 'https://shop.example.com/1', 'part_number': 'EX-100B', 'name': 'TEST DATA links', 'quote': 'TEST DATA Example Cayenne Lowering Links EX-100A'}]}})
    br, pg, st = open_app(p, d); tab(pg, 'research'); pg.evaluate("S.sel.veh=''; S.sel.job='11111111-0000-0000-0000-00000000000a'; render()"); pg.wait_for_timeout(150)
    t = pg.text_content('#view')
    ok('STATUS: marketplace, inaccessible and rejected are told apart', 'retained as unverified lead' in t and 'Page not accessible' in t)
    ok('STATUS: a mismatched part number is listed as rejected', 'does not match it exactly' in t)
    pg.page.set_viewport_size({'width': 1360, 'height': 2600}); pg.wait_for_timeout(200)
    pg.locator('.cd', has=pg.locator('.ch', has_text='Known part number')).last.screenshot(path=f'{SHOTS}/f_status.png')
    for i, c in enumerate(pg.locator('.cd', has_text='does not match it exactly').all()[-1:]): c.screenshot(path=f'{SHOTS}/f_partno.png')
    br.close()
print(f'\n{len(res)} checks, {len(fail)} failed'); sys.exit(1 if fail else 0)
