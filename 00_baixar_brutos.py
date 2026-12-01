# -*- coding: utf-8 -*-
"""Passo 00 - Baixa os dados brutos que faltam em disco para os anos pedidos (por padrão 2016, 2017 e 2018):
  - SINASC: SINASC_AAAA_csv.zip, do OpenDataSUS (mesma origem dos anos já baixados);
  - CNES, leitos: LT<UF><AAMM>.dbc, 27 UFs x 12 competências por ano, do FTP do DATASUS.
Os arquivos vão para as pastas de dados brutos dos projetos de origem (comum.SINASC_ZIPS e comum.CNES_LT). O que já
está em disco não é baixado de novo. Pode ser interrompido e retomado.

Uso:  py -3.12 00_baixar_brutos.py            # 2016 2017 2018
      py -3.12 00_baixar_brutos.py 2016
"""
import ftplib, os, sys, time, urllib.request
import comum
comum.utf8()

ANOS = sys.argv[1:] or ["2016", "2017", "2018"]
URL = "https://s3.sa-east-1.amazonaws.com/ckan.saude.gov.br/SINASC/csv/SINASC_{ano}_csv.zip"
PASTA_FTP = "/dissemin/publicos/CNES/200508_/Dados/LT"
SIGLAS = sorted(v[0] for v in comum.UF.values())

for ano in ANOS:
    dst = os.path.join(comum.SINASC_ZIPS, f"SINASC_{ano}_csv.zip")
    if os.path.exists(dst) and os.path.getsize(dst) > 1_000_000:
        print(f"SINASC {ano}: já em disco ({os.path.getsize(dst) // 1_048_576} MB)"); continue
    print(f"SINASC {ano}: baixando", flush=True); t0 = time.time()
    tmp = dst + ".part"
    urllib.request.urlretrieve(URL.format(ano=ano), tmp)
    os.replace(tmp, dst)
    print(f"SINASC {ano}: {os.path.getsize(dst) // 1_048_576} MB em {time.time() - t0:.0f}s", flush=True)

import io, threading
from concurrent.futures import ThreadPoolExecutor
local = threading.local()

def conecta():
    ftp = ftplib.FTP("ftp.datasus.gov.br", timeout=20)       # a conexão de dados falha de vez em quando: prazo curto e nova tentativa
    ftp.login()                                              # acesso anônimo
    ftp.cwd(PASTA_FTP)
    return ftp

def baixa(a):
    """Devolve None se baixou, ou o texto do erro."""
    dst = os.path.join(comum.CNES_LT, a); ultimo = ""
    for tentativa in range(10):
        try:
            if getattr(local, "ftp", None) is None: local.ftp = conecta()
            buf = io.BytesIO()
            local.ftp.retrbinary("RETR " + a, buf.write)
            if not buf.getvalue(): raise IOError("arquivo vazio")
            with open(dst + ".part", "wb") as f: f.write(buf.getvalue())
            os.replace(dst + ".part", dst)
            return None
        except ftplib.error_perm as e:                       # arquivo não existe no servidor
            return str(e)
        except Exception as e:
            ultimo = repr(e)
            try: local.ftp.close()
            except Exception: pass
            local.ftp = None; time.sleep(1 + tentativa)
    return ultimo

alvo = [f"LT{uf}{ano[2:]}{m:02d}.dbc" for ano in ANOS for m in range(1, 13) for uf in SIGLAS]
for a in os.listdir(comum.CNES_LT):                          # sobras de uma rodada interrompida
    if a.endswith(".part"): os.remove(os.path.join(comum.CNES_LT, a))
falta = [a for a in alvo if not (os.path.exists(os.path.join(comum.CNES_LT, a)) and os.path.getsize(os.path.join(comum.CNES_LT, a)) > 0)]
print(f"CNES-LT: {len(alvo)} arquivos pedidos, {len(falta)} a baixar", flush=True)
t0 = time.time(); erros = []
with ThreadPoolExecutor(max_workers=4) as ex:
    for i, (a, e) in enumerate(zip(falta, ex.map(baixa, falta)), 1):
        if e: erros.append((a, e))
        if i % 100 == 0 or i == len(falta):
            print(f"  {i}/{len(falta)} ({time.time() - t0:.0f}s) | com erro: {len(erros)}", flush=True)
tam = sum(os.path.getsize(os.path.join(comum.CNES_LT, a)) for a in alvo if os.path.exists(os.path.join(comum.CNES_LT, a)))
print(f"CNES-LT: {sum(1 for a in alvo if os.path.exists(os.path.join(comum.CNES_LT, a)))} de {len(alvo)} em disco ({tam // 1_048_576} MB)")
for a, e in erros[:20]: print("  ERRO:", a, e)
sys.exit(1 if erros else 0)
