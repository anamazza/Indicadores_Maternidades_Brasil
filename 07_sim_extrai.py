# -*- coding: utf-8 -*-
"""Passo 07 - Extrai do SIM os óbitos ocorridos em estabelecimento de saúde que podem entrar nos indicadores de
mortalidade materna, fetal, neonatal e perinatal, de TODOS os estabelecimentos do Brasil (01/12/2026).

Fonte: os mesmos arquivos do painel de Mortalidade (Mortalidade Indicadores/Pipeline_Python):
  sim/DO<UF><AAAA>.dbc    declarações de óbito, 27 UFs por ano (os arquivos são por UF de residência)
  dofet/DOFET<AA>.dbc     óbitos fetais, arquivo nacional por ano
Colunas: as de extrai_periodo.py daquele projeto.

Para não carregar todos os óbitos do país, fica só o que pode ser óbito materno ou neonatal; a regra exata é
aplicada depois, no passo 08, igual à do painel:
  - candidato a materno: causa básica do capítulo O, B20 a B24, D39.2, E23.0, A34, M83.0 ou F53;
  - candidato a neonatal: idade em minutos, horas ou dias no campo IDADE, ou até 27 dias entre nascimento e óbito.
Só entram registros com código de estabelecimento (CODESTAB). Os fetais entram todos (com CODESTAB).

Uso:  py -3.12 07_sim_extrai.py            # todos os anos com arquivos em disco
      py -3.12 07_sim_extrai.py 2025
Saída: base/sim_do_<ano>.parquet e base/sim_dofet_<ano>.parquet
"""
import os, re, sys, time
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import date
import comum

SIM = os.path.join(comum.DOC, "Mortalidade Indicadores", "Pipeline_Python", "sim")
DOFET = os.path.join(comum.DOC, "Mortalidade Indicadores", "Pipeline_Python", "dofet")
UFS = sorted(v[0] for v in comum.UF.values())
COLS_DO = ["DTOBITO", "DTNASC", "IDADE", "SEXO", "CAUSABAS", "CODESTAB", "LOCOCOR", "OBITOGRAV", "OBITOPUERP",
           "OBITOPARTO", "PESO", "SEMAGESTAC", "GESTACAO", "TIPOBITO", "IDADEMAE", "NUMERODO"]
COLS_FET = ["DTOBITO", "CODESTAB", "CAUSABAS", "OBITOPARTO", "PESO", "SEMAGESTAC", "GESTACAO", "TIPOBITO", "NUMERODO"]
MAT3 = {"B20", "B21", "B22", "B23", "B24", "F53"}; MAT4 = {"D392", "E230", "A34", "M830"}


def _data(s):
    if len(s) != 8 or not s.isdigit(): return None
    try: return date(int(s[4:]), int(s[2:4]), int(s[:2]))
    except ValueError: return None


def le(caminho, cols, fetal):
    """Um arquivo: (registros mantidos como listas na ordem de cols, total lido, com estabelecimento)."""
    sys.path.insert(0, comum.EXTRACAO_SIH)
    import datasus_dbc, dbf_rapido
    dados = datasus_dbc.decompress_bytes(open(caminho, "rb").read())
    pos = [0]
    def leia(n):
        f = dados[pos[0]:pos[0] + n]; pos[0] += n; return f
    existentes = {c[0] for c in dbf_rapido._esquema(leia)[3]}
    pedir = [c for c in cols if c in existentes]
    out = []; total = com = 0
    for r in dbf_rapido.registros_bytes(dados, pedir, rotulo=os.path.basename(caminho)):
        total += 1
        if not r["CODESTAB"]: continue
        com += 1
        if not fetal:
            cb = re.sub(r"[^A-Z0-9]", "", r["CAUSABAS"].upper())
            mat = cb[:1] == "O" or cb[:3] in MAT3 or cb in MAT4 or cb[:3] == "A34"
            u = r["IDADE"].zfill(3)
            neo = u[0] in "012"
            if not neo:
                a, b = _data(r["DTOBITO"].zfill(8)), _data(r["DTNASC"].zfill(8))
                neo = a is not None and b is not None and 0 <= (a - b).days <= 27
            if not (mat or neo): continue
        out.append([r.get(c) for c in cols])
    return out, total, com, [c for c in cols if c not in existentes]


def tarefa(ano, uf):
    if uf == "FET":
        return ano, uf, le(os.path.join(DOFET, f"DOFET{ano[2:]}.dbc"), COLS_FET, True)
    return ano, uf, le(os.path.join(SIM, f"DO{uf}{ano}.dbc"), COLS_DO, False)


if __name__ == "__main__":
    comum.utf8()
    import pandas as pd
    anos = sys.argv[1:] or [str(a) for a in range(2016, 2027)]
    for ano in anos:
        faltam = [f"DO{uf}{ano}.dbc" for uf in UFS if not os.path.exists(os.path.join(SIM, f"DO{uf}{ano}.dbc"))]
        if not os.path.exists(os.path.join(DOFET, f"DOFET{ano[2:]}.dbc")): faltam.append(f"DOFET{ano[2:]}.dbc")
        if faltam:
            print(f"{ano}: faltam {len(faltam)} arquivos ({' '.join(faltam[:5])}); ano pulado"); continue
        t0 = time.time(); do = []; fet = []; lidos = com = 0; ausentes = set()
        with ProcessPoolExecutor(max_workers=6) as ex:
            futs = [ex.submit(tarefa, ano, uf) for uf in UFS + ["FET"]]
            for f in as_completed(futs):
                _, uf, (recs, total, c, aus) = f.result()
                ausentes |= {f"{uf}:{x}" for x in aus}
                if uf == "FET": fet = recs; n_fet = total
                else: do += [r + [uf] for r in recs]; lidos += total; com += c
        pd.DataFrame(do, columns=COLS_DO + ["uf_arq"]).astype(object).where(lambda d: d.notna(), None).to_parquet(os.path.join(comum.BASE, f"sim_do_{ano}.parquet"))
        pd.DataFrame(fet, columns=COLS_FET).to_parquet(os.path.join(comum.BASE, f"sim_dofet_{ano}.parquet"))
        print(f"{ano}: {lidos:,} óbitos lidos, {com:,} em estabelecimento, {len(do):,} mantidos | fetais: {n_fet:,} lidos, {len(fet):,} em estabelecimento "
              f"({time.time() - t0:.0f}s)" + (f" | colunas ausentes: {sorted(ausentes)[:6]}" if ausentes else ""), flush=True)
