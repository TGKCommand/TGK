"""Withdrawn-price and manual-dispute display. Same stubs as test_pic_prod.py: no real network.
PIC_DISPUTE may point at a JSON export of sandbox rows {comps, disputes, fixes}; without it, built-in TEST DATA of the same shape is used.
Run: PIC_DATA=tools/pic/data.json PIC_SHOTS=shots python3 tools/pic/test_pic_dispute.py   (from the repo root)"""
src = open('tools/pic/test_pic_prod.py').read().split('\nwith sync_playwright() as p:')[0]
exec(src)
A, B = '8cd5452a-2ed5-42ad-af6d-6cf081773b9a', '27f1822c-4b9a-4196-ba84-1c0289f17a97'
def sample():
    def comp(i, name, url, price, cur, comp_, appl, ev_id, quote):
        return {'id': i, 'name': name, 'url': url, 'mfr': {'name': 'TEST'}, 'price': price, 'currency': cur, 'price_observed_at': '2026-12-22T14:00:00+00:00' if price else None, 'component': comp_, 'applicability': appl, 'basis': 'full_page', 'claimed_fitment': None, 'dimensions': {},
                'ev': {'id': ev_id, 'evidence_type': 'retailer', 'claim': 'listing', 'quote': quote, 'confidence': 70, 'extracted': {'basis': 'full_page'}, 'src': {'url': url, 'domain': url.split('/')[2], 'source_type': 'retailer', 'http_status': 200}}}
    note = lambda i, c, ev, price, cur, claim: {'id': i, 'claim': claim, 'retrieved_at': '2026-12-22T16:43:49+00:00', 'extracted': {'correction_of': c, 'previous': {'evidence_id': ev, 'price': price, 'currency': cur, 'component': 'link_rod', 'applicability': 'ambiguous', 'claimed_fitment': None}}}
    return {'comps': [comp(A, 'TEST Cayenne links', 'https://edgymods.com/product/cayenne-lift/', None, None, 'unknown', 'ambiguous', 'ev-a', 'Cayenne links ... $209.99'),
                      comp(B, 'TEST A8 kit', 'https://creationsmotorsport.com/x', 69.98, 'GBP', 'link_rod', 'family_only', 'ev-b', 'A8 kit ... £69.98')],
            'disputes': [{'id': 'd1', 'competitor_product_id': A, 'historical_evidence_id': 'ev-a', 'reason': 'price_other_product', 'detail': 'Lift kit page; the price is another product.'}],
            'fixes': [note('n-a', A, 'ev-a', 209.99, 'USD', 'CORRECTION: price withdrawn'), note('n-b', B, 'ev-b', 69.98, 'GBP', 'CORRECTION: fit narrowed to family_only')]}
J = json.load(open(os.environ['PIC_DISPUTE'])) if os.environ.get('PIC_DISPUTE') else sample()
LABEL = 'WITHDRAWN — PRICE BELONGS TO A DIFFERENT PRODUCT'
def fixtures(**over):
    d = with_extras(REAL); d.update(copy.deepcopy(J)); d.update(over); d['reviews'] = over.get('reviews', [])
    d['capps'] = [{'competitor_product_id': B, 'vehicle_id': d['vehicles'][0]['id']}]; return d
def drawer(pg, cid):
    pg.evaluate("i => compDetail(i)", cid); pg.wait_for_timeout(150)
    return pg.text_content('#drawer')
def snap(pg, name, h=2000):
    pg.page.set_viewport_size({'width': 1360, 'height': h}); pg.wait_for_timeout(200); pg.locator('#drawer').screenshot(path=f'{SHOTS}/{name}.png')
with sync_playwright() as p:
    br, pg, st = open_app(p, fixtures()); tab(pg, 'comp'); pg.evaluate("S.sel.veh=''; render()"); pg.wait_for_timeout(150)
    rows = {k: pg.locator(f'tr[data-comp="{k}"]').text_content() for k in (A, B)}
    ok('LIST: the disputed record says so and shows no 209.99', 'Manually disputed' in rows[A] and '209.99' not in rows[A], rows[A])
    ok('LIST: the other record is not marked', 'disputed' not in rows[B] and '69.98' in rows[B], rows[B])
    t = drawer(pg, A); current = t[:t.index('Evidence record')]
    ok('A: banner and current record show no price', 'MANUALLY DISPUTED' in current and 'none recorded' in current and '209.99' not in current, current[:300])
    ok('A: historical evidence is labelled withdrawn', LABEL in t and 'Original quotation — ' + LABEL in t)
    ok('A: original quotation and source URL are still there', '$209.99' in t and pg.locator('#drawer a[href="https://edgymods.com/product/cayenne-lift/"]').count() > 0)
    ok('A: the correction note sits with the evidence', 'Correction note' in t and 'Values before the correction: price 209.99 USD' in t)
    ok('A: never a verified price', pg.evaluate("i => verifiedPrice(S.data.comps.filter(c => c.id === i)[0])", A) is False)
    ok('A: not even if the record carried a price again', pg.evaluate("i => { var c = JSON.parse(JSON.stringify(S.data.comps.filter(x => x.id === i)[0])); c.price = 209.99; c.basis = 'full_page'; c.ev.extracted.fields = {price: {status: 'verified'}}; return verifiedPrice(c); }", A) is False)
    snap(pg, 'disputed_withdrawn')
    t = drawer(pg, B); current = t[:t.index('Evidence record')]
    ok('B: keeps GBP 69.98 and family only, not disputed', '69.98 GBP' in current and 'DISPUTED' not in t and LABEL not in t, current[:300])
    ok('B: its correction note is shown', 'Correction note' in t and 'family_only' in t)
    snap(pg, 'creations_preserved')
    ok('PAGE: no script errors', not st['errs'], st['errs']); ok('PAGE: nothing was written', not st.get('writes') and not st['posts'], st.get('writes')); br.close()
    d = fixtures(reviews=[{'dispute_id': J['disputes'][0]['id']}]); br, pg, st = open_app(p, d); t = drawer(pg, A)
    ok('AFTER REVIEW: the price stays withdrawn, the dispute banner goes', LABEL in t and 'MANUALLY DISPUTED' not in t); br.close()
    d = fixtures(); d['comps'][-1]['ev']['id'] = 'ev-newer'
    d['holds'] = [{'id': 'h1', 'matched_competitor_id': B, 'match_reason': 'known part number', 'payload': {'name': 'TEST reseller copy', 'url': 'https://reseller.example/x'}}]
    br, pg, st = open_app(p, d); t = drawer(pg, B)
    ok('NEW EVIDENCE: the correction note stays with the product', 'Corrections to this product' in t and 'CORRECTION: fit narrowed' in t, t[:400])
    ok('HELD: the listing is shown with its reason', 'held for review' in t and 'TEST reseller copy' in t and 'known part number' in t); br.close()
    d = fixtures(disputes=[], fixes=[]); br, pg, st = open_app(p, d); t = drawer(pg, B)
    ok('NO TABLES/NOTES: the screen works as before', 'Correction note' not in t and '69.98' in t and not st['errs'], st['errs']); br.close()
print(f'{len(res)} checks, {len(fail)} failed'); sys.exit(1 if fail else 0)
