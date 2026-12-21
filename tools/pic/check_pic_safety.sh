#!/bin/sh
# Release guard for the Parts Intelligence Center PRODUCTION build (TGK_PartsIntel.html + its entry in index.html).
# Fails if the build could reach the sandbox or the old project, holds a secret or any key other than the intended publishable key,
# signs in on its own, or mixes production and sandbox configuration. Run from the repo root. Needs only sh and grep.
f=TGK_PartsIntel.html; idx=index.html; bad=0
PROD_REF=piamamighqiielfztgic; SANDBOX_REF=jorrsiirfvvdovabdubh; OLD_REF=xniszzimurheihfrjgcl
PROD_KEY=sb_publishable_JHTuiKlkCD_EHoyDtWtKsQ_gyQ6kgfJ
fail(){ echo "FAIL: $1"; bad=1; }
chk(){ file=$3; if grep -nE "$1" "$file" >/dev/null; then fail "$2 ($file)"; grep -nE "$1" "$file" | cut -c1-150; fi; }
[ -f "$f" ] && [ -f "$idx" ] || { echo "FAIL: run from the repo root (TGK_PartsIntel.html and index.html needed)"; exit 1; }

# 1. no sandbox / retired project reference anywhere in the production build files
for file in "$f" "$idx"; do
  chk "$SANDBOX_REF" 'sandbox project reference present' "$file"
  chk "$OLD_REF" 'retired project reference present' "$file"
done
chk '[Ss][Aa][Nn][Dd][Bb][Oo][Xx]' 'the word sandbox appears in the tool file' "$f"
chk 'tgk_pic_sandbox_session' 'sandbox session key present' "$f"

# 2. secrets: no service-role / secret key, no JWT-shaped key (legacy anon keys are rejected too), no other publishable key
chk 'service_role|SERVICE_ROLE|sb_secret_' 'service-role or secret key present' "$f"
chk 'eyJ[A-Za-z0-9_-]{20,}' 'JWT-shaped key present' "$f"
chk 'sb_secret_|sbp_[0-9a-f]{20,}' 'management or secret token present' "$idx"
keys=$(grep -oE 'sb_publishable_[A-Za-z0-9_-]+' "$f" | sort -u)
[ "$keys" = "$PROD_KEY" ] || fail "publishable keys in the tool must be exactly the production key, found: $keys"
n=$(grep -oE "SB_KEY *= *'[^']*'" "$f" | wc -l); [ "$n" = 1 ] || fail "expected exactly one SB_KEY definition, found $n"
grep -qE "SB_KEY *= *'$PROD_KEY'" "$f" || fail "SB_KEY is not the intended production publishable key"

# 3. host: SB_URL is built from the production ref; no other supabase host literal; one outbound path (pfetch)
grep -qE "PROD_REF *= *'$PROD_REF'" "$f" || fail "PROD_REF is not the production project reference"
grep -qE "SB_URL = 'https://' \+ PROD_REF \+ '\.supabase\.co'" "$f" || fail "SB_URL is not built from PROD_REF"
grep -qE "SB_HOST = PROD_REF \+ '\.supabase\.co'" "$f" || fail "SB_HOST is not built from PROD_REF"
other=$(grep -oE "https?://[A-Za-z0-9_.-]+\.supabase\.(co|in|net)" "$f" | sort -u | tr '\n' ' ')
[ -z "$other" ] || fail "literal supabase host in the tool (only PROD_REF-built URLs are allowed): $other"
nf=$(grep -cE '(^|[^A-Za-z_.])fetch\(' "$f"); [ "$nf" = 1 ] || fail "expected exactly one fetch( call (inside pfetch), found $nf"
grep -qE "u\.host !== SB_HOST" "$f" || fail "pfetch host check missing"
chk 'XMLHttpRequest|sendBeacon|WebSocket|EventSource|importScripts|<script[^>]*src=' 'another network path or external script' "$f"

# 4. authentication: Command Center hand-off only
chk 'grant_type=|/auth/v1/token|signInWith|type=.password' 'the tool signs in on its own' "$f"
chk 'tgk_cc_session|localStorage\.setItem|sessionStorage\.setItem' 'the tool stores or reads a session' "$f"
grep -qE "d\.source === 'TGK_CC' && d\.type === 'AUTH_TOKEN'" "$f" || fail "AUTH_TOKEN handler with source === 'TGK_CC' missing"
grep -qE "e\.source !== window\.parent" "$f" || fail "message sender check (e.source !== window.parent) missing"
grep -qE "CC_TRUST\.test\(e\.origin" "$f" || fail "message origin check missing"
grep -qE "p\.ref !== PROD_REF" "$f" && grep -qE "m\[1\] !== PROD_REF" "$f" || fail "token project checks (ref and iss) missing"
grep -qE "p\.role !== 'authenticated'" "$f" || fail "token role check missing"

# 5. Command Center entry
grep -qE "var PARTSINTEL_URL = 'https://command\.tgkmotorsport\.com/TGK_PartsIntel\.html'" "$idx" || fail "index.html: absolute production URL for the tool missing"
grep -qE "openToolUrl\('Parts Intelligence', url, \{id:'partsintel', noAuth:false" "$idx" || fail "index.html: Parts Intelligence must open with noAuth:false"
chk "id:'partsintel', noAuth:true" 'index.html opens Parts Intelligence with noAuth:true' "$idx"
chk "Parts Intelligence[^<]*\(sandbox\)" 'index.html card still says sandbox' "$idx"

[ $bad = 0 ] && echo "PIC production safety check passed"; exit $bad
