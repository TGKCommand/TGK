#!/bin/sh
# Guard for the Parts Intelligence Center UI (sandbox build). Fails if the file could reach production or hold a secret.
f=TGK_PartsIntel.html; bad=0
chk(){ if grep -nE "$1" "$f" >/dev/null; then echo "FAIL: $2"; grep -nE "$1" "$f" | cut -c1-160; bad=1; fi; }
chk 'piamamighqiielfztgic|xniszzimurheihfrjgcl' 'production project reference present'
chk 'service_role|SERVICE_ROLE|sb_secret_' 'service-role or secret key present'
chk 'tgk_cc_session' 'reads the Command Center (production) session'
chk "AUTH_TOKEN'[^)]*SB_|access_token: *d\.access_token" 'forwards a Command Center token'
n=$(grep -oE "https://[A-Za-z0-9_-]+\.supabase\.co" "$f" | sort -u | tr '\n' ' ')
[ -z "$n" ] || { echo "FAIL: literal supabase host found (only SB_URL built from SANDBOX_REF is allowed): $n"; bad=1; }
grep -qE "SB_URL = 'https://' \+ SANDBOX_REF \+ '\.supabase\.co'" "$f" || { echo "FAIL: SB_URL is not built from SANDBOX_REF"; bad=1; }
grep -qE "SANDBOX_REF *= *'jorrsiirfvvdovabdubh'" "$f" || { echo "FAIL: sandbox ref guard missing"; bad=1; }
[ $bad = 0 ] && echo "PIC safety check passed"; exit $bad
