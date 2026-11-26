import urllib.request
import re

url = 'http://127.0.0.1:8000/'
req = urllib.request.Request(url)
with urllib.request.urlopen(req) as resp:
    html = resp.read().decode('utf-8')

links = re.findall(r'(?:src|href)="(/static/[^"]+)"', html)
print(f"Total static asset references found: {len(links)}")

failed = 0
for link in sorted(set(links)):
    full_url = f"http://127.0.0.1:8000{link}"
    try:
        with urllib.request.urlopen(full_url, timeout=5) as r:
            size_kb = len(r.read()) / 1024
            print(f" [200 OK] {link} ({size_kb:.1f} KB)")
    except Exception as e:
        print(f" [FAILED] {link} -> {e}")
        failed += 1

if failed == 0:
    print(f"\nSUCCESS: All {len(set(links))} static assets served with HTTP 200 OK!")
else:
    print(f"\nWARNING: {failed} assets failed to load.")
