# -*- coding: utf-8 -*-
"""Passo 02b - Natureza jurídica, pela API de dados abertos do CNES, dos estabelecimentos com nascidos vivos em
algum período que não aparecem nos arquivos de leitos (CNES-LT) de nenhum ano e não estavam no cadastro levantado em
setembro de 2026 (base/cnes_cadastro_2025.json, que só cobre quem teve nascimento em 2025).

A consulta envia só o código CNES. O cadastro devolvido é o ATUAL, não o do ano do nascimento.
Uso:  py -3.12 02b_cnes_cadastro_api.py     (pode ser interrompido e retomado; grava a cada 200 consultas)
Saída: base/cnes_cadastro_api_todos.json  ->  {cnes: {"nome", "razao", "natjur", "uf", "mun", "esfera"} ou {"erro": "404"}}
"""
import json, os, sys, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
import comum
comum.utf8()
B = lambda n: os.path.join(comum.BASE, n)
DST = B("cnes_cadastro_api_todos.json")

LT = json.load(open(B("cnes_leitos_por_ano.json"), encoding="utf-8"))
cad = json.load(open(B("cnes_cadastro_2025.json"), encoding="utf-8"))
st = json.load(open(B("cnes_404_via_st.json"), encoding="utf-8"))
feito = json.load(open(DST, encoding="utf-8")) if os.path.exists(DST) else {}
alvo = set()
for per in comum.periodos_prontos():
    for c in json.load(open(B(f"nv_todos_estab_{per}.json"), encoding="utf-8"))["estabelecimentos"]:
        if c == comum.SEM or c in cad or c in st or c in feito: continue
        if any(L.get(c, {}).get("natjur") for L in LT.values()): continue
        alvo.add(c)
alvo = sorted(alvo)
print(f"a consultar: {len(alvo):,} | já consultados: {len(feito):,}", flush=True)

def consulta(c):
    if not c.isdigit(): return c, {"erro": "código inválido"}
    for t in range(4):
        try:
            r = urllib.request.urlopen(urllib.request.Request(f"https://apidadosabertos.saude.gov.br/cnes/estabelecimentos/{int(c)}",
                                                              headers={"User-Agent": "Mozilla/5.0"}), timeout=30)
            j = json.loads(r.read())
            return c, {"nome": j.get("nome_fantasia") or "", "razao": j.get("nome_razao_social") or "",
                       "natjur": str(j.get("descricao_natureza_juridica_estabelecimento") or ""),
                       "uf": j.get("codigo_uf"), "mun": j.get("codigo_municipio"), "esfera": j.get("descricao_esfera_administrativa") or ""}
        except urllib.error.HTTPError as e:
            if e.code == 404: return c, {"erro": "404"}
            time.sleep(2 + 2 * t)
        except Exception:
            time.sleep(2 + 2 * t)
    return c, None                                              # indisponível: fica para a próxima rodada

t0 = time.time(); falhas = 0
with ThreadPoolExecutor(max_workers=6) as ex:
    for i, (c, r) in enumerate(ex.map(consulta, alvo), 1):
        if r is None: falhas += 1
        else: feito[c] = r
        if i % 200 == 0 or i == len(alvo):
            json.dump(feito, open(DST, "w", encoding="utf-8"), ensure_ascii=False)
            print(f"  {i:,}/{len(alvo):,} ({time.time() - t0:.0f}s) | sem resposta: {falhas}", flush=True)
json.dump(feito, open(DST, "w", encoding="utf-8"), ensure_ascii=False)
ok = sum(1 for v in feito.values() if not v.get("erro")); nj = sum(1 for v in feito.values() if v.get("natjur"))
print(f"gravado {DST}: {len(feito):,} consultados, {ok:,} encontrados, {nj:,} com natureza jurídica, "
      f"{sum(1 for v in feito.values() if v.get('erro') == '404'):,} não encontrados (404), {falhas} sem resposta")
