# -*- coding: utf-8 -*-
"""Passo 00b - Baixa do FTP do DATASUS os arquivos do SIM e do SIH/SUS dos anos que faltam em disco, para levar a
mortalidade e a internação do painel até 2016 (pedido de 01/12/2026):
  - SIM, declarações de óbito:  DO<UF><AAAA>.dbc   (SIM/CID10/DORES)        -> Mortalidade Indicadores/Pipeline_Python/sim
  - SIM, óbitos fetais:         DOFET<AA>.dbc      (SIM/CID10/DOFET)        -> Mortalidade Indicadores/Pipeline_Python/dofet
  - SIH/SUS, AIH reduzida:      RD<UF><AAMM>.dbc   (SIHSUS/200801_/Dados)   -> Projeto Apresentações Internação/Extracao_SIH/dados/brutos/sih
Os arquivos vão para as pastas de dados brutos dos projetos de origem. O que já está em disco não é baixado de novo;
pode ser interrompido e retomado.

Uso:  py -3.12 00b_baixar_sim_sih.py sim 2016 2017 2018
      py -3.12 00b_baixar_sim_sih.py sih 2016 2017 2018
"""
import ftplib, os, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
import comum
comum.utf8()
QUAL = sys.argv[1]; ANOS = sys.argv[2:]
SIGLAS = sorted(v[0] for v in comum.UF.values())
MORT = os.path.join(comum.DOC, "Mortalidade Indicadores", "Pipeline_Python")
if QUAL == "sim":
    alvo = [("/dissemin/publicos/SIM/CID10/DORES", f"DO{uf}{a}.dbc", os.path.join(MORT, "sim")) for a in ANOS for uf in SIGLAS]
    alvo += [("/dissemin/publicos/SIM/CID10/DOFET", f"DOFET{a[2:]}.dbc", os.path.join(MORT, "dofet")) for a in ANOS]
elif QUAL == "sih":
    alvo = [("/dissemin/publicos/SIHSUS/200801_/Dados", f"RD{uf}{a[2:]}{m:02d}.dbc", os.path.join(comum.EXTRACAO_SIH, "dados", "brutos", "sih"))
            for a in ANOS for m in range(1, 13) for uf in SIGLAS]
else:
    sys.exit("uso: 00b_baixar_sim_sih.py sim|sih AAAA ...")
falta = [t for t in alvo if not (os.path.exists(os.path.join(t[2], t[1])) and os.path.getsize(os.path.join(t[2], t[1])) > 0)]
print(f"{QUAL.upper()} {' '.join(ANOS)}: {len(alvo)} arquivos pedidos, {len(falta)} a baixar", flush=True)
local = threading.local()

def baixa(t):
    """Devolve (arquivo, None) se baixou, ou (arquivo, erro)."""
    pasta_ftp, arq, pasta = t; dst = os.path.join(pasta, arq); ultimo = ""
    for tentativa in range(12):
        try:
            if getattr(local, "ftp", None) is None:
                local.ftp = ftplib.FTP("ftp.datasus.gov.br", timeout=45); local.ftp.login()
            with open(dst + ".part", "wb") as f:
                local.ftp.retrbinary(f"RETR {pasta_ftp}/{arq}", f.write, blocksize=262144)
            if os.path.getsize(dst + ".part") == 0: raise IOError("arquivo vazio")
            os.replace(dst + ".part", dst)
            return arq, None
        except ftplib.error_perm as e:                       # arquivo não existe no servidor
            return arq, str(e)
        except Exception as e:
            ultimo = repr(e)
            try: local.ftp.close()
            except Exception: pass
            local.ftp = None; time.sleep(1 + tentativa)
    return arq, ultimo

t0 = time.time(); erros = []; mb = 0
with ThreadPoolExecutor(4) as ex:
    for i, (arq, err) in enumerate(ex.map(baixa, falta), 1):
        if err: erros.append((arq, err))
        if i % 25 == 0 or i == len(falta):
            print(f"  {i}/{len(falta)} ({time.time() - t0:.0f}s) | com erro: {len(erros)}", flush=True)
tam = sum(os.path.getsize(os.path.join(t[2], t[1])) for t in alvo if os.path.exists(os.path.join(t[2], t[1])))
print(f"{QUAL.upper()}: {sum(1 for t in alvo if os.path.exists(os.path.join(t[2], t[1])))} de {len(alvo)} em disco ({tam // 1_048_576} MB)")
for a, e in erros[:40]: print("  ERRO:", a, e)
