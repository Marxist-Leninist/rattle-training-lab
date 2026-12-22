from pathlib import Path
import re, hashlib, base64
file=Path(__file__).resolve().parents[1]/'web/index.html'
text=file.read_bytes()
def h(tag):
    return base64.b64encode(hashlib.sha256(re.search(b'<'+tag+b'>(.*?)</'+tag+b'>',text,re.S).group(1)).digest()).decode()
csp=f"default-src 'none'; script-src 'sha256-{h(b'script')}'; style-src 'sha256-{h(b'style')}'; base-uri 'none'; form-action 'none'"
text=re.sub(br'(http-equiv="Content-Security-Policy" content=")[^"]+(")',lambda m:m[1]+csp.encode()+m[2],text)
file.write_bytes(text)
(Path(__file__).resolve().parent/'csp.txt').write_text(csp+"; frame-ancestors 'none'\n")
