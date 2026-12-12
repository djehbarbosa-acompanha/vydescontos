"""IndexNow: avisa Bing (e o ChatGPT, que busca pelo Bing), Yandex e outros quando as páginas mudam.
Manda as URLs do sitemap 1x por dia, depois do push (o site já publicado). A chave é pública por definição
(o arquivo docs/<chave>.txt prova que o site é nosso); não é senha.

Rodar: python motor/indexnow.py
"""
import json, os, re, urllib.request
from datetime import datetime, timedelta, timezone

BRT = timezone(timedelta(hours=-3))
SITE = "vydescontos.com.br"
CHAVE = "4cf4df3d8f1e05e606097a9bd95d4931"
ESTADO = "data/indexnow.json"


def urls():
    xml = open("docs/sitemap.xml", encoding="utf-8").read()
    return re.findall(r"<loc>([^<]+)</loc>", xml) + [f"https://{SITE}/llms.txt"]


def enviar(forcar=False):
    hoje = datetime.now(BRT).date().isoformat()
    try:
        est = json.load(open(ESTADO, encoding="utf-8"))
    except Exception:
        est = {}
    if est.get("ultimo") == hoje and not forcar:
        print("IndexNow: já avisado hoje")
        return False
    corpo = json.dumps({"host": SITE, "key": CHAVE, "keyLocation": f"https://{SITE}/{CHAVE}.txt", "urlList": urls()}).encode()
    req = urllib.request.Request("https://api.indexnow.org/indexnow", data=corpo,
                                 headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            st = r.status
    except urllib.error.HTTPError as e:
        st = e.code
    except Exception as e:
        print("IndexNow: falhou", e)
        return False
    print("IndexNow:", st, "(200/202 = recebido)")
    if st in (200, 202):
        json.dump({"ultimo": hoje, "urls": len(urls())}, open(ESTADO, "w", encoding="utf-8"))
        return True
    return False


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    import sys
    enviar("--forcar" in sys.argv)
