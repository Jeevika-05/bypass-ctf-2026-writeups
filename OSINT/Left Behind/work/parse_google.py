import re, html, json, sys

path = sys.argv[1] if len(sys.argv) > 1 else 'work/rs/google.html'
s = open(path, encoding='utf-8', errors='ignore').read()
print('len', len(s))
for pat in ['Karanjade', 'Dighi', 'Digha', 'hill', 'Hill', 'Pune', 'Mumbai', 'Maharashtra',
            'Visual matches', 'Navi', 'Panvel', 'Thane', 'Nashik', 'Aurangabad', 'Tekdi']:
    print(pat, len(re.findall(pat, s)))

text = re.sub(r'<script.*?</script>', '', s, flags=re.S)
text = re.sub(r'<style.*?</style>', '', text, flags=re.S)
text = re.sub(r'<[^>]+>', ' ', text)
text = html.unescape(re.sub(r'\s+', ' ', text))
print('TEXT>>>', text[:6000])
