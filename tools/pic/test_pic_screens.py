"""The five areas (v1.3.0): Dashboard, Parts Search, Competitors, Research, Review. Same stubs as test_pic_prod.py: no real network.
Run: PIC_DATA=tools/pic/data.json PIC_SHOTS=shots python3 tools/pic/test_pic_screens.py   (from the repo root)"""
src = open('tools/pic/test_pic_prod.py').read().split('\nwith sync_playwright() as p:')[0]
exec(src)
with sync_playwright() as p:
    D = mock(REAL); q7 = [v for v in D['vehicles'] if v['model'] == 'Q7'][0]; a8 = [v for v in D['vehicles'] if v['model'] == 'A8'][0]
    D['comps'][-3]['claimed_fitment'] = 'Fits every Q7 ever made'
    pn = {'id': 'bbbbbbbb-0000-0000-0000-000000000009', 'number': '4G0412019A', 'kind': 'oem', 'description': None, 'lifecycle': None, 'mfr': None}; D['pnums'].append(pn)
    keep = json.dumps(D, sort_keys=True)
    br, pg, st = open_app(p, D)
    ok('AREAS: exactly the five areas', pg.locator('button.tab').all_inner_texts() and [t.split('\n')[0].split(' ')[0] for t in pg.locator('button.tab').all_inner_texts()] == ['Dashboard', 'Parts', 'Competitors', 'Research', 'Review'], pg.locator('button.tab').all_inner_texts())
    t = txt(pg)
    ok('DASH: says what needs attention, with buttons', 'Needs your attention' in t and '4G0412019A' in t and pg.locator('#view .row button').count() >= 3)
    pg.click('#view button:has-text("Open part")'); pg.wait_for_selector('#drawer.on'); ok('DASH: "Open part" opens that part', 'NEEDS REVIEW' in pg.text_content('#dbody')); pg.click('#dclose')
    pg.click('#view button:has-text("See what\'s missing") >> nth=0'); pg.wait_for_timeout(80); ok('DASH: "See what\'s missing" opens that car\'s product page', pg.evaluate('S.view') == 'opp' and 'Why it is not scored' in txt(pg))
    tab(pg, 'overview'); ok('DASH: the limits are still there', 'No demo or sample records are used' in txt(pg))
    # search
    tab(pg, 'parts'); ok('SEARCH: starts with all cars and hides nothing', pg.input_value('#vsel') == '' or pg.locator('[data-allcars]').count() == 1)
    pick(pg, 'All vehicles')
    pg.fill('#pq', '4m0 616 571 b'); pg.wait_for_timeout(100); ok('SEARCH: part number with spaces and small letters is found', pg.locator('tbody tr[data-cat]', has_text='4M0616571B').count() == 1)
    pg.fill('#pq', 'rival.example'); pg.wait_for_timeout(100); ok('SEARCH: a competitor site finds its listing', pg.locator('#view .row[data-comp]').count() == 1)
    pg.fill('#pq', 'audi q7'); pg.wait_for_timeout(100); ok('SEARCH: a car is found and opens its page', pg.locator('#view .row[data-car]').count() == 1)
    pg.click('#view .row[data-car]'); pg.wait_for_timeout(80); ok('SEARCH: car result opens the car', pg.evaluate('S.view') == 'vehicles' and pg.evaluate('S.sel.veh') == q7['id'])
    tab(pg, 'parts'); ok('CAR: a chosen car is announced, with a way out', 'only.' in txt(pg) and pg.locator('[data-allcars]').count() == 1)
    pg.fill('#pq', ''); pg.wait_for_timeout(80); ok('SEARCH: says what is still missing for the car', 'Still missing for this car' in txt(pg))
    pg.fill('#pq', 'zzzz-nothing'); pg.wait_for_timeout(80); ok('SEARCH: no match says so', 'No saved part matches' in txt(pg) and 'No saved competitor listing matches' in txt(pg))
    pg.fill('#pq', '')
    # competitors
    tab(pg, 'comp'); ok('COMP: opens on all cars even after a car was chosen elsewhere', pg.input_value('#csel') == '' and pg.locator('#view tbody tr[data-comp]').count() == len(D['comps']))
    pick(pg, 'Q7'); t = txt(pg)
    ok('COMP: the other listings start folded away', pg.locator('#others').count() == 1 and not pg.is_visible('#others .row >> nth=0'))
    head = pg.locator('#view thead th').all_inner_texts()
    ok('COMP: seller claim and confirmed fit are separate columns', [h.lower() for h in head].count('seller says it fits') == 1 and [h.lower() for h in head].count('fit we could confirm') == 1, head)
    ok('COMP: listings not confirmed for the car are shown apart, not hidden', 'Not confirmed for this car' in t and pg.locator('#view .row[data-comp]').count() == len(D['comps']) - pg.locator('#view tbody tr[data-comp]').count())
    pg.click('#view tbody tr[data-comp] >> nth=0'); pg.wait_for_selector('#drawer.on'); d = pg.text_content('#dbody')
    ok('COMP: the listing shows claim and confirmation side by side', 'What the seller says' in d and 'Fits every Q7 ever made' in d and 'What we could confirm' in d and 'Not checked by us' in d); pg.click('#dclose')
    # research
    tab(pg, 'research'); t = txt(pg)
    ok('RESEARCH: warns about cost and about changing saved information', 'paid research services' in t and 'It can change saved information' in t and 'does not mark anything as verified' in t)
    ok('RESEARCH: the time limit is not presented as search thoroughness', 'does not change how hard it searches' in t and pg.locator('#rj-depth option').all_inner_texts() == ['Up to 15 minutes', 'Up to 1 hour', 'Up to 3 hours'])
    pg.click('tr[data-job] >> nth=0'); pg.wait_for_timeout(100); t = txt(pg)
    ok('RESEARCH: a run opens with a plain result', 'Kept by this run' in t and 'Turned away' in t)
    ok('RESEARCH: technical details are folded away until asked for', not pg.is_visible('#tech table >> nth=0') and pg.is_visible('#tech summary'))
    pg.click('#tech summary'); pg.wait_for_timeout(80); ok('RESEARCH: and open on request', pg.is_visible('#tech table >> nth=0'))
    pg.evaluate('render()'); ok('RESEARCH: they stay open when the screen refreshes', pg.is_visible('#tech table >> nth=0'))
    ok('RESEARCH: a result stands alone, with a way back', pg.locator('#rj-go').count() == 0 and pg.locator('#newres').count() == 1)
    pg.click('#newres'); pg.wait_for_timeout(80); ok('RESEARCH: and the form comes back', pg.locator('#rj-go').count() == 1)
    # counts agree
    tab(pg, 'overview'); n = pg.locator('#view .two3 .ch .n').inner_text().strip(); kp = pg.locator('.kp > div[data-view="review"] .kv').inner_text().strip()
    badge = pg.locator('button.tab[data-view="review"] .ct'); b = badge.inner_text().strip() if badge.count() else '0'
    ok('COUNTS: tile, list and Review badge agree', n == kp == b, (n, kp, b))
    ok('WORDING: no internal wording or UTC times on the dashboard', not any(w in txt(pg) for w in ['UTC', 'sensor_with_link', 'source_url', 'Phase6']))
    # review
    tab(pg, 'review'); t = txt(pg)
    ok('REVIEW AREA: says it cannot decide anything', 'not available in PIC yet' in t and '4G0412019A' in t)
    ok('REVIEW AREA: no decision control', not any(re.search('approve|verif|reject|sign off', b, re.I) for b in pg.locator('#view button, #view input, #view select').all_inner_texts()) and pg.locator('#view input, #view select').count() == 0)
    ok('SAFETY: walking every screen wrote nothing and changed no data', not st['posts'] and not st.get('writes') and json.dumps(D, sort_keys=True) == keep, (st['posts'], st.get('writes')))
    ok('PAGE: no script errors, production host only', not st['errs'] and st['hosts'] == {SB}, st['errs']); br.close()

    br, pg, st = open_app(p, D, mode='nodisp')
    ok('PRODUCTION SHAPE: without the dispute tables no error is shown', 'could not be read' not in txt(pg).lower())
    for v in ['parts', 'comp', 'research', 'review']:
        tab(pg, v); assert 'could not be read' not in txt(pg).lower()
    ok('PRODUCTION SHAPE: every area opens', not st['errs'], st['errs']); br.close()
print(f'\n{len(res)} checks, {len(fail)} failed'); sys.exit(1 if fail else 0)
