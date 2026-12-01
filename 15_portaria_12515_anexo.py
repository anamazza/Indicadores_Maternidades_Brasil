# -*- coding: utf-8 -*-
"""Passo 15 - Extrai o Anexo da Portaria GM/MS nº 12.515, de 19/11/2026 (DOU de 23/11/2026), que distribui recursos às
maternidades de entidades privadas sem fins lucrativos com partos no SUS em 2025: UF, código IBGE, município, CNES,
estabelecimento, gestão da produção, quantidade de partos e valor.

Uso:  py -3.12 15_portaria_12515_anexo.py "<caminho do PDF da portaria>"
Saída: base/portaria_12515_anexo.json  (uma linha por estabelecimento e gestão, como no Anexo)
Confere a soma das quantidades e dos valores com a linha TOTAL do Anexo.
"""
import json, os, re, sys
import pdfplumber
import comum
comum.utf8()
PDF = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.expanduser("~"), "Downloads", "portaria-gm-ms-12-515.pdf")

limpa = lambda s: re.sub(r"\s+", " ", (s or "").replace("\n", " ")).strip()
linhas, total, pend = [], None, None
with pdfplumber.open(PDF) as pdf:
    for pg in pdf.pages:
        tabelas = pg.extract_tables()
        if any(len(c) == 1 for tab in tabelas for c in tab if any(c)):
            # página em que o pdfplumber devolve a tabela inteira numa célula só (a última): lê com o PyMuPDF, que traz
            # nove colunas, com as sete do Anexo nas posições 1 a 7
            import pymupdf
            tabelas = []
            for t in pymupdf.open(PDF)[pg.page_number - 1].find_tables().tables:
                ext = t.extract()
                assert all(len(l) == 9 for l in ext), [len(l) for l in ext]
                tabelas.append([l[1:8] for l in ext])
        for tab in tabelas:
            tab = [[limpa(c) for c in cel] for cel in tab]
            # algumas tabelas vêm com colunas vazias nas bordas: saem as colunas sem nenhum conteúdo
            usadas = [j for j in range(max(len(c) for c in tab)) if any(j < len(c) and c[j] for c in tab)]
            tab = [[c[j] if j < len(c) else "" for j in usadas] for c in tab]
            for cel in tab:
                if not any(cel) or cel[0] == "UF": continue
                if cel[0] == "TOTAL":
                    total = cel; continue
                if len(cel) != 7: raise SystemExit(f"linha com {len(cel)} colunas na página {pg.page_number}: {cel}")
                # linha partida entre duas páginas: a primeira parte vem sem o estabelecimento e o valor
                if pend is not None:
                    cel = [a or b for a, b in zip(pend, cel)] if not cel[0] else cel
                    pend = None
                if cel[0] and (not cel[3] or not cel[6]):
                    pend = cel; continue
                linhas.append(cel)
assert pend is None, pend

saida = []
for uf, ibge, mun, estab, gestao, qtd, valor in linhas:
    m = re.match(r"^(\d{7}) - (.+)$", estab)
    assert m, estab
    assert re.fullmatch(r"\d{6}", ibge) and gestao in ("ESTADUAL", "MUNICIPAL"), (uf, ibge, gestao)
    v = re.sub(r"[^\d,]", "", valor).replace(",", ".")
    saida.append({"uf": uf, "ibge": ibge, "municipio": mun, "cnes": m.group(1), "nome": m.group(2), "gestao": gestao,
                  "partos": int(qtd.replace(".", "")), "valor": round(float(v), 2)})
# a UF do Distrito Federal está como "#N/D" no Anexo
for r in saida:
    if r["uf"] == "#N/D":
        assert r["ibge"].startswith("53"), r
        r["uf"] = "DF"; r["ufNoAnexo"] = "#N/D"
    assert comum.UF[r["ibge"][:2]][0] == r["uf"], r

tq = int(total[5].replace(".", "")); tv = round(float(re.sub(r"[^\d,]", "", total[6]).replace(",", ".")), 2)
sq = sum(r["partos"] for r in saida); sv = round(sum(r["valor"] for r in saida), 2)
cnes = {r["cnes"] for r in saida}
rep = sorted({r["cnes"] for r in saida if sum(1 for x in saida if x["cnes"] == r["cnes"]) > 1})
print(f"linhas: {len(saida)} | estabelecimentos distintos: {len(cnes)} | em duas linhas (gestão dupla): {rep}")
print(f"partos: soma {sq:,} | TOTAL do Anexo {tq:,} | valor: soma {sv:,.2f} | TOTAL do Anexo {tv:,.2f}")
assert sq == tq and abs(sv - tv) < 0.005, "a soma não fecha com o TOTAL do Anexo"
json.dump(saida, open(os.path.join(comum.BASE, "portaria_12515_anexo.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print("gravado base/portaria_12515_anexo.json")
