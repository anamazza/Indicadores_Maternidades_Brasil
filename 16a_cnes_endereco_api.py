# -*- coding: utf-8 -*-
"""Passo 16a - Endereço dos estabelecimentos do Anexo da Portaria GM/MS nº 12.515/2026, pela API de dados abertos do CNES.
Os arquivos públicos do CNES (ST e cadastro geral) não trazem logradouro; a API traz endereço, número, bairro, CEP e
telefone do cadastro atual. A consulta envia só o código CNES.

Uso:  py -3.12 16a_cnes_endereco_api.py     (pode ser interrompido e retomado)
Saída: base/cnes_endereco_portaria.json  ->  {cnes: {"endereco", "numero", "bairro", "cep", "telefone", "razao", "atualizadoEm"} ou {"erro": "404"}}
"""
import json, os, sys, time, urllib.error, urllib.request
from concurrent.futures import ThreadPoolExecutor
import comum
comum.utf8()
B = lambda n: os.path.join(comum.BASE, n)
DST = B("cnes_endereco_portaria.json")
alvo = sorted({r["cnes"] for r in json.load(open(B("portaria_12515_anexo.json"), encoding="utf-8"))})
feito = json.load(open(DST, encoding="utf-8")) if os.path.exists(DST) else {}
falta = [c for c in alvo if c not in feito]
print(f"estabelecimentos: {len(alvo)} | a consultar: {len(falta)}", flush=True)

def consulta(c):
    for t in range(4):
        try:
            r = urllib.request.urlopen(urllib.request.Request(f"https://apidadosabertos.saude.gov.br/cnes/estabelecimentos/{int(c)}",
                                                              headers={"User-Agent": "Mozilla/5.0"}), timeout=30)
            j = json.loads(r.read()); s = lambda k: str(j.get(k) or "").strip()
            return c, {"endereco": s("endereco_estabelecimento"), "numero": s("numero_estabelecimento"), "bairro": s("bairro_estabelecimento"),
                       "cep": s("codigo_cep_estabelecimento"), "telefone": s("numero_telefone_estabelecimento"), "razao": s("nome_razao_social"),
                       "fantasia": s("nome_fantasia"), "natjur": s("descricao_natureza_juridica_estabelecimento"), "mun": s("codigo_municipio"),
                       "atualizadoEm": s("data_atualizacao")}
        except urllib.error.HTTPError as e:
            if e.code == 404: return c, {"erro": "404"}
            time.sleep(2 + 2 * t)
        except Exception:
            time.sleep(2 + 2 * t)
    return c, None

t0 = time.time(); sem = 0
with ThreadPoolExecutor(4) as ex:
    for i, (c, v) in enumerate(ex.map(consulta, falta), 1):
        if v is None: sem += 1
        else: feito[c] = v
        if i % 150 == 0 or i == len(falta):
            json.dump(feito, open(DST, "w", encoding="utf-8"), ensure_ascii=False)
            print(f"  {i}/{len(falta)} ({time.time() - t0:.0f}s) | sem resposta: {sem}", flush=True)
ok = [v for v in feito.values() if "erro" not in v]
print(f"gravado {DST}: {len(feito)} consultados, {len(ok)} encontrados, {sum(1 for v in ok if v['endereco'])} com endereço, "
      f"{sum(1 for v in feito.values() if 'erro' in v)} não encontrados, {sem} sem resposta")
