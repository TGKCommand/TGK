"""Changed values, listing history and product matching (v1.4.0). Same stubs as test_pic_prod.py: no real network.
Run: PIC_DATA=tools/pic/data.json PIC_SHOTS=shots python3 tools/pic/test_pic_history.py   (from the repo root)"""
src = open('tools/pic/test_pic_prod.py').read().split('\nwith sync_playwright() as p:')[0]
exec(src)
CSV = ('Handle,Title,Option1 Value,Variant SKU,Variant Price,Status\n'
       'll-q7,"Lowering Links, Audi Q7 4M",Default Title,TGK-LL-Q7,89.00,active\n'
       'adj,Headlight Adjustment Link Q7,Default Title,TGK-LL-ADJ01,19.00,active\n'
       'mount,"Motor mount ""Track""",Street,TGK-MM-S,120.00,active\n'
       'mount,,Track,TGK-MM-T,140.00,\n'
       'mount,,,,,\n')
with sync_playwright() as p:
    D = mock(REAL); first = D['comps'][-3]; first['price'] = 110; first['currency'] = 'USD'; first['component'] = 'link_rod'; first['claimed_fitment'] = 'Audi Q7'
    D['changes'] = [{'id': 'ch1', 'competitor_product_id': first['id'], 'field': 'price', 'current_value': {'price': 110, 'currency': 'USD'}, 'proposed_value': {'price': 125, 'currency': 'USD'}, 'seen_at': '2026-12-22T20:00:00+00:00', 'status': 'pending'},
                    {'id': 'ch2', 'competitor_product_id': first['id'], 'field': 'claimed_fitment', 'current_value': 'Audi Q7', 'proposed_value': '<img src=x onerror=alert(1)>', 'seen_at': '2026-12-22T20:00:00+00:00', 'status': 'pending'}]
    D['obs'] = [{'origin': 'research', 'seen_at': '2026-12-22T20:00:00+00:00', 'payload': {'price': 125, 'currency': 'USD'}}, {'origin': 'baseline', 'seen_at': '2026-12-21T16:00:00+00:00', 'payload': {'price': 110, 'currency': 'USD', 'claimed_fitment': 'Audi Q7'}}]
    D['shop'] = []; D['variants'] = []; D['matches'] = []
    br, pg, st = open_app(p, D)
    ok('HIST: dashboard says changed values are waiting and nothing was replaced', '2 changed values waiting for you' in txt(pg) and 'Nothing was replaced' in txt(pg))
    tab(pg, 'review'); t = txt(pg)
    ok('HIST: review shows saved value beside what research found', '110.00 USD' in t and '125.00 USD' in t and 'Seen' in t)
    ok('HIST: page text from research is shown as text, never run', '<img src=x onerror=alert(1)>' in t and pg.locator('#view img').count() == 0)
    badge = lambda: int(pg.locator('button.tab[data-view="review"] .ct').inner_text()) if pg.locator('button.tab[data-view="review"] .ct').count() else 0
    n0 = badge()
    st['page'].screenshot(path=f'{SHOTS}/h1_review.png')
    pg.click('[data-accept="ch1"]'); pg.wait_for_timeout(400)
    ok('HIST: accept asks first, then sends one decision', 'stays in the history' in st['dialogs'][-1] and st['posts'][-1] == {'rpc': 'pi_decide_change', 'p': {'change_id': 'ch1', 'decision': 'accept'}}, st['posts'])
    pg.click('[data-keep="ch2"]'); pg.wait_for_timeout(400)
    ok('HIST: keep sends a keep decision', st['posts'][-1]['p'] == {'change_id': 'ch2', 'decision': 'keep'})
    ok('HIST: decided items leave the list and the count drops', 'Nothing is waiting.' in txt(pg) and badge() == n0 - 2, (n0, badge()))
    tab(pg, 'comp'); pg.click(f'#view tbody tr[data-comp="{first["id"]}"] td >> nth=0'); pg.wait_for_selector('#drawer.on'); pg.wait_for_timeout(300); d = pg.text_content('#dbody')
    ok('HIST: a listing shows every time it was seen', 'Every time it was seen' in d and 'Saved before history began' in d and 'Research' in d and '125 USD' in d and '110 USD' in d); pg.click('#dclose')
    # products
    pg.click('button.sub[data-view="ours"]'); pg.wait_for_timeout(100)
    ok('SHOP: with no file yet, says so', 'No product file has been loaded yet' in txt(pg))
    pg.locator('#shopfile').set_input_files({'name': 'products.csv', 'mimeType': 'text/csv', 'buffer': CSV.encode()}); pg.wait_for_timeout(800)
    load = [x for x in st['posts'] if x['rpc'] == 'pi_load_shop_snapshot']
    rows = load[-1]['p']['rows'] if load else []
    ok('SHOP: the export is read correctly (quoted commas, second variant, picture row skipped)', [r['sku'] for r in rows] == ['TGK-LL-Q7', 'TGK-LL-ADJ01', 'TGK-MM-S', 'TGK-MM-T'] and rows[0]['title'] == 'Lowering Links, Audi Q7 4M' and rows[2]['title'] == 'Motor mount "Track"' and rows[3]['title'] == rows[2]['title'] and rows[3]['status'] == 'active', rows)
    ok('SHOP: asked before saving, and says Shopify does not change', 'Nothing in Shopify changes' in st['dialogs'][-1])
    ok('SHOP: every listing starts as not matched', pg.locator('#view tbody tr').count() == len(D['comps']) and f'Not matched yet ({len(D["comps"])})' in pg.inner_text('#mf'))
    pg.click(f'[data-match="{first["id"]}"]'); pg.wait_for_selector('#drawer.on'); d = pg.text_content('#dbody')
    ok('SHOP: the headlight link is never offered for a ride-height listing', 'TGK-LL-Q7' in d and 'TGK-LL-ADJ01' not in d and 'title mentions' in d)
    pg.fill('#mq', 'mm-t'); pg.wait_for_timeout(100); ok('SHOP: searching our products narrows the list', pg.locator('#mlist tbody tr').count() == 1)
    pg.fill('#mq', ''); pg.click('#mlist [data-sku="TGK-LL-Q7"]'); pg.wait_for_timeout(300)
    row = pg.locator('#view tbody tr', has_text='TGK-LL-Q7').inner_text()
    ok('SHOP: a person-confirmed match shows our price', '89.00 USD' in row, row)
    ok('SHOP: no difference is worked out from an unchecked price', ('their price is not checked' in row) != ('Ours is' in row), row)
    tab(pg, 'comp'); pg.click('button.sub[data-view="ours"]'); pg.select_option('#mf', 'we_sell'); pg.wait_for_timeout(100)
    ok('SHOP: "We sell it" filter', pg.locator('#view tbody tr').count() == 1)
    pg.click(f'[data-match="{first["id"]}"]'); pg.wait_for_selector('#drawer.on'); pg.click('[data-setmatch="we_do_not_sell"]'); pg.wait_for_timeout(300); pg.select_option('#mf', 'we_do_not_sell'); pg.wait_for_timeout(100)
    ok('SHOP: can be marked as something we do not sell', pg.locator('#view tbody tr').count() == 1)
    pg.select_option('#mf', 'all')
    ok('PAGE: no script errors, production host only, no direct table writes', not st['errs'] and st['hosts'] == {SB} and not st.get('writes'), (st['errs'], st.get('writes'))); br.close()

    D['changes'] = [{'id': 'ch3', 'competitor_product_id': first['id'], 'field': 'price', 'current_value': None, 'proposed_value': {'price': 130, 'currency': 'USD'}, 'seen_at': '2026-12-22T20:00:00+00:00', 'status': 'pending'}]
    br, pg, st = open_app(p, D, admin=False); tab(pg, 'review'); ok('STAFF: sees what is waiting', '130.00 USD' in txt(pg) and 'An administrator decides' in txt(pg))
    ok('STAFF: no accept or keep buttons', pg.locator('[data-accept], [data-keep]').count() == 0)
    tab(pg, 'comp'); pg.click('button.sub[data-view="ours"]'); ok('STAFF: cannot load or match products', pg.locator('#shopfile, [data-match]').count() == 0); br.close()

    O = mock(REAL); br, pg, st = open_app(p, O); tab(pg, 'comp')
    ok('OLD DATABASE: no new buttons and no error without the new tables', pg.locator('button.sub').count() == 0 and 'Could not find' not in txt(pg)); tab(pg, 'review')
    ok('OLD DATABASE: review says it cannot decide anything, as before', 'not available in PIC yet' in txt(pg) and 'Changed values' not in txt(pg)); br.close()
print(f'\n{len(res)} checks, {len(fail)} failed'); sys.exit(1 if fail else 0)
