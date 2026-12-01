# -*- coding: utf-8 -*-
"""Passo 16 - Perfil no CNES de cada estabelecimento do Anexo da Portaria GM/MS nº 12.515/2026 (maternidades de entidades
privadas sem fins lucrativos com partos no SUS em 2025): cadastro, endereço, natureza jurídica, tipo, gestão, leitos por
especialidade e habilitações vigentes, além dos nascidos vivos de 2025 (SINASC) e dos partos pagos pelo SUS (SIH).

Fontes do CNES: os mesmos arquivos do Painel de Perfil e Estrutura (Indicadores_Brasil/habilitacoes/build_universo.py),
todos da mesma competência: LT (leitos), HB (habilitações), ST (cadastro) e TAB_CNES (CADGERBR: nome, razão social e
endereço; HABILITA: descrição das habilitações; TP_ESTAB, NATJUR e TPGESTAO: rótulos).

Uso:  py -3.12 16_perfil_cnes_portaria.py [AAMM]        (padrão 2609 = setembro/2026)
Saída: base/perfil_portaria_12515.json
"""
import json, os, re, struct, sys, zipfile
from collections import Counter, defaultdict
import comum
comum.utf8()
sys.path.insert(0, comum.EXTRACAO_SIH)
import datasus_dbc
B = lambda n: os.path.join(comum.BASE, n)
COMP = sys.argv[1] if len(sys.argv) > 1 else "2609"
BRUTOS = os.path.join(comum.EXTRACAO_SIH, "dados", "brutos")
AUX = os.path.join(BRUTOS, "cnes_aux", f"TAB_CNES_{COMP}")
HABIL = os.path.join(comum.DOC, "Página principal", "habilitacoes")
IBGE_ZIP = os.path.join(comum.DOC, "Malhas", "BR_Municipios_2024.zip")
UFS = sorted(v[0] for v in comum.UF.values())
OBST = ("10", "43")
NEO = ("41", "65", "80", "81", "82", "92", "93")
UTI_NEO, UCI_NEO = ("80", "81", "82"), ("65", "92", "93")
UTI_AD, UTI_PED = ("74", "75", "76"), ("77", "78", "79")
# famílias de habilitações de interesse materno e infantil: as mesmas do Painel de Perfil e Estrutura (painel_app.js)
FAMILIAS = [("hgpar", "Alto risco (HGPAR)", ["1420"]), ("utin", "UTI neonatal", ["2610", "2611"]), ("ucinco", "UCINCo", ["2802"]),
            ("ucinca", "UCINCa (Canguru)", ["2803"]), ("utiped", "UTI pediátrica", ["2603", "2606"]), ("utia", "UTI adulto", ["2601", "2604"]),
            ("hac", "Hospital Amigo da Criança", ["1416", "1404"]), ("casa", "Casa da Gestante, Bebê e Puérpera", ["1415"]),
            ("cpn", "Centro de Parto Normal", ["1418", "1419", "1411", "1412"]), ("triagem", "Triagem neonatal", ["1406", "1407", "1408", "1409"]),
            ("laq", "Laqueadura", ["1901"]), ("vas", "Vasectomia", ["1902"])]
NATUREZA = {"3069": "Fundação privada", "3999": "Associação privada", "3077": "Serviço social autônomo", "3301": "Organização social (OS)",
            "3220": "Organização religiosa", "3131": "Entidade sindical"}


def registros_dbf(dados, pedidos, codificacao="latin-1"):
    n, tam_cab, tam_reg = struct.unpack("<IHH", dados[4:12])
    campos, pos, p = [], 1, 32
    while dados[p:p + 1] not in (b"\r", b"\x00"):
        d = dados[p:p + 32]
        campos.append((d[0:11].split(b"\x00")[0].decode("ascii"), pos, d[16])); pos += d[16]; p += 32
    falta = [c for c in pedidos if c not in {c[0] for c in campos}]
    if falta: raise KeyError(f"campos ausentes no DBF: {falta}")
    recorte = [(nm, a, a + t) for nm, a, t in campos if nm in pedidos]
    for i in range(n):
        b = tam_cab + i * tam_reg
        if dados[b:b + 1] == b"*": continue
        yield {nm: dados[b + a:b + z].decode(codificacao).strip() for nm, a, z in recorte}

def dbc(tipo, sub, uf):
    return datasus_dbc.decompress_bytes(open(os.path.join(BRUTOS, sub, f"{tipo}{uf}{COMP}.dbc"), "rb").read())

def inteiro(v):
    try: return int(float(v or 0))
    except ValueError: return 0

def cnv(nome):
    """Tabela de conversão do TabWin: código -> rótulo."""
    saida = {}
    for l in open(os.path.join(AUX, nome), encoding="latin-1").read().splitlines()[1:]:
        m = re.match(r"^\s*(?:\d+\s+)?\d+\s{2}(.+?)\s{2,}(\S.*?)\s*$", l)
        if not m: continue
        for cod in m.group(2).split(","):
            cod = cod.strip()
            if cod and "-" not in cod: saida.setdefault(cod, m.group(1).strip())
    return saida

ANEXO = json.load(open(B("portaria_12515_anexo.json"), encoding="utf-8"))
alvo = {r["cnes"] for r in ANEXO}
print(f"competência do CNES: {COMP} | estabelecimentos do Anexo: {len(alvo)}")

# ---- leitos
leitos = defaultdict(dict)
for uf in UFS:
    for r in registros_dbf(dbc("LT", "cnes_lt", uf), ("CNES", "CODLEITO", "QT_EXIST", "QT_SUS")):
        if r["CNES"] in alvo:
            v = leitos[r["CNES"]].setdefault(r["CODLEITO"].zfill(2), [0, 0]); v[0] += inteiro(r["QT_EXIST"]); v[1] += inteiro(r["QT_SUS"])
# ---- cadastro
st = {}
for uf in UFS:
    for r in registros_dbf(dbc("ST", "cnes_st", uf), ("CNES", "CODUFMUN", "COD_CEP", "VINC_SUS", "TPGESTAO", "TP_UNID", "NAT_JUR", "CENTRCIR", "CENTROBS", "ATENDHOS")):
        if r["CNES"] in alvo: st[r["CNES"]] = dict(r, uf=uf)
# ---- habilitações vigentes
hb = defaultdict(list)
for uf in UFS:
    for r in registros_dbf(dbc("HB", "cnes_hb", uf), ("CNES", "SGRUPHAB", "CMPT_INI", "CMPT_FIM", "NULEITOS")):
        if r["CNES"] in alvo: hb[r["CNES"]].append([r["SGRUPHAB"], r["CMPT_INI"], r["CMPT_FIM"], inteiro(r["NULEITOS"])])
# ---- nome, razão social e endereço
cad = {}
bruto = open(os.path.join(AUX, "CADGERBR.dbf"), "rb").read()
for r in registros_dbf(bruto, ("CNES", "FANTASIA", "RAZ_SOCI", "LOGRADOU", "NUM_END", "COMPLEME", "BAIRRO", "COD_CEP", "CODUFMUN", "EXCLUIDO", "DATAINCL")):
    if r["CNES"] in alvo: cad[r["CNES"]] = r
del bruto
ds_hab = {r["CD_HABILIT"]: r["DS_HABIL"] for r in registros_dbf(open(os.path.join(AUX, "HABILITA.DBF"), "rb").read(), ("CD_HABILIT", "DS_HABIL"))}
# códigos novos sem descrição na tabela do DATASUS: vale a descrição da consulta ao CNES guardada no Painel de Perfil e Estrutura
for _x in json.load(open(os.path.join(HABIL, "dados.json"), encoding="utf-8"))["tipos"]:
    if not ds_hab.get(_x["co"]) and _x.get("ds"): ds_hab[_x["co"]] = _x["ds"]
tp_estab = cnv("TP_ESTAB.CNV"); natjur_cnv = cnv("NATJUR.CNV"); esp_leito = cnv("Esp_leit.CNV")
GESTAO = {"D": "Dupla", "E": "Estadual", "M": "Municipal", "S": "Sem gestão", "Z": "Sem gestão"}
cat = json.load(open(os.path.join(HABIL, "leitos_catalogo.json"), encoding="utf-8"))["codigos"]
nome_mun = {r["CD_MUN"][:6]: r["NM_MUN"] for r in registros_dbf(zipfile.ZipFile(IBGE_ZIP).read("BR_Municipios_2024.dbf"), ("CD_MUN", "NM_MUN"), "utf-8")}
TERR, NOMES_MAC, NOMES_RS = comum.territorio_saude()
# razão social: a da consulta ao CNES de setembro de 2026 (completa), quando existe; senão a do cadastro geral, que vem como
# "CNPJ nn.nnn.nnn/nnnn-nn-NOME" e cortada
CAD_API = json.load(open(B("cnes_cadastro_2025.json"), encoding="utf-8"))
def razao(c, g):
    r = (CAD_API.get(c, {}).get("razao") or "").strip()
    return r or re.sub(r"^CNPJ [\d./-]+-", "", g.get("RAZ_SOCI", "")).strip()

# ---- nascidos vivos (SINASC), tipo pela regra da coordenação e partos pagos pelo SUS (SIH, passo 14a)
TIPO = json.load(open(B("tipo_por_estabelecimento.json"), encoding="utf-8"))["2025"]
PARTOS_TODOS = json.load(open(B("sih_partos_sus.json"), encoding="utf-8")) if os.path.exists(B("sih_partos_sus.json")) else {}
PARTOS = PARTOS_TODOS.get("2025", {})
# séries para a trajetória de cada unidade: nascidos vivos de 2016 a 2026 (passo 01), leitos obstétricos SUS e natureza por ano
# (passo 02) e AIH de parto pelas competências de 2023 a 2025 (passo 14a)
NV_SERIE = {}
for _p in comum.periodos_prontos():
    _e = json.load(open(B(f"nv_todos_estab_{_p}.json"), encoding="utf-8"))["estabelecimentos"]
    NV_SERIE[_p] = {c: _e[c]["total"] for c in alvo if c in _e}
LT_ANO = json.load(open(B("cnes_leitos_por_ano.json"), encoding="utf-8"))

# endereço e telefone: API de dados abertos do CNES (passo 16a), porque os arquivos públicos não trazem o logradouro
END_API = json.load(open(B("cnes_endereco_portaria.json"), encoding="utf-8")) if os.path.exists(B("cnes_endereco_portaria.json")) else {}
def endereco(c, g):
    a = END_API.get(c) or {}
    if a.get("endereco"):
        rua = a["endereco"] + (", " + a["numero"] if a.get("numero") else "")
        return rua + (" - " + a["bairro"] if a.get("bairro") else "")
    return ", ".join(x for x in (g.get("LOGRADOU", ""), g.get("NUM_END", ""), g.get("COMPLEME", ""), g.get("BAIRRO", "")) if x)
soma = lambda L, cods, i: sum(L[c][i] for c in cods if c in L)
unid = {}
for c in sorted(alvo):
    lin = [r for r in ANEXO if r["cnes"] == c]
    s, g, L = st.get(c), cad.get(c, {}), leitos.get(c, {})
    mun = (s or {}).get("CODUFMUN") or g.get("CODUFMUN") or lin[0]["ibge"]
    mac, rs = TERR.get(mun, ("", ""))
    nj = (s or {}).get("NAT_JUR", "")
    hs = sorted(hb.get(c, []))
    cods = {h[0] for h in hs}
    t = TIPO.get(c)
    unid[c] = {
        "nome": g.get("FANTASIA") or lin[0]["nome"], "razao": razao(c, g), "nomeAnexo": lin[0]["nome"],
        "uf": lin[0]["uf"], "ibge": mun, "municipio": nome_mun.get(mun, lin[0]["municipio"]), "ibgeAnexo": lin[0]["ibge"],
        "macro": NOMES_MAC.get(mac, ""), "regiaoSaude": NOMES_RS.get(rs, ""),
        "endereco": endereco(c, g), "telefone": (END_API.get(c) or {}).get("telefone", ""),
        "cep": g.get("COD_CEP") or (s or {}).get("COD_CEP", ""),
        "natjur": nj, "natureza": NATUREZA.get(nj) or natjur_cnv.get(nj, ""), "tipoEstab": tp_estab.get((s or {}).get("TP_UNID", ""), ""),
        "gestaoCnes": GESTAO.get((s or {}).get("TPGESTAO", ""), ""), "noCadastro": bool(s), "excluido": g.get("EXCLUIDO", "") not in ("", "0"),
        "centroObstetrico": (s or {}).get("CENTROBS") == "1", "centroCirurgico": (s or {}).get("CENTRCIR") == "1",
        # portaria
        "gestaoProducao": [r["gestao"] for r in lin], "partosPortaria": sum(r["partos"] for r in lin), "valor": round(sum(r["valor"] for r in lin), 2),
        # leitos (existentes, SUS)
        "leitosTot": [sum(v[0] for v in L.values()), sum(v[1] for v in L.values())],
        "leitosObst": [soma(L, OBST, 0), soma(L, OBST, 1)],
        "utiNeo": [soma(L, UTI_NEO, 0), soma(L, UTI_NEO, 1)], "uciNeo": [soma(L, UCI_NEO, 0), soma(L, UCI_NEO, 1)],
        "utiAdulto": [soma(L, UTI_AD, 0), soma(L, UTI_AD, 1)], "utiPed": [soma(L, UTI_PED, 0), soma(L, UTI_PED, 1)],
        "leitos": {k: v for k, v in sorted(L.items()) if v[0] or v[1]},
        # habilitações
        "habilitacoes": hs, "familias": [f[0] for f in FAMILIAS if cods & set(f[2])],
        # SINASC e SIH
        "inclusaoCnes": g.get("DATAINCL", ""),
        "nvSerie": {p: NV_SERIE[p].get(c, 0) for p in NV_SERIE},
        "obstSusSerie": {p: LT_ANO[p][c]["obstSusAno"] for p in LT_ANO if c in LT_ANO[p]},
        "natSerie": {p: LT_ANO[p][c]["natjur"] for p in LT_ANO if c in LT_ANO[p]},
        "partosComp": {a: PARTOS_TODOS.get("comp" + a, {}).get(c, 0) for a in ("2023", "2024", "2025")},
        "nv2025": t["nv"] if t else 0, "tipoRegra": t["tipo"] if t else "", "natjur2025": t["natjur"] if t else "", "partosSih2025": PARTOS.get(c, 0),
    }

saida = {"competenciaCnes": f"20{COMP[:2]}-{COMP[2:]}", "familias": [{"id": f[0], "rot": f[1], "codigos": f[2]} for f in FAMILIAS],
         "habilitacoes": {k: ds_hab.get(k, "") for k in sorted({h[0] for u in unid.values() for h in u["habilitacoes"]})},
         "leitosCatalogo": {k: cat.get(k) or [esp_leito.get(k, ""), ""] for k in sorted({k for u in unid.values() for k in u["leitos"]})}, "unidades": unid}
json.dump(saida, open(B("perfil_portaria_12515.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
U = list(unid.values())
print(f"gravado base/perfil_portaria_12515.json: {len(U)} estabelecimentos")
print("  sem registro no cadastro (ST) da competência:", [c for c, u in unid.items() if not u["noCadastro"]])
print("  marcados como excluídos no cadastro geral:", [c for c, u in unid.items() if u["excluido"]])
print("  sem leitos no arquivo:", sum(1 for u in U if not u["leitosTot"][0]), "| sem leito obstétrico existente:", sum(1 for u in U if not u["leitosObst"][0]),
      "| sem leito obstétrico SUS:", sum(1 for u in U if not u["leitosObst"][1]), "| sem habilitação:", sum(1 for u in U if not u["habilitacoes"]))
print("  natureza jurídica (ST):", dict(Counter(u["natjur"] + " " + u["natureza"] for u in U).most_common()))
print("  tipo de estabelecimento:", dict(Counter(u["tipoEstab"] for u in U).most_common()))
print("  gestão no CNES:", dict(Counter(u["gestaoCnes"] for u in U)), "| município diferente do Anexo:", [(c, u["ibge"], u["ibgeAnexo"]) for c, u in unid.items() if u["ibge"] != u["ibgeAnexo"]])
print("  sem nascidos vivos no SINASC de 2025:", sum(1 for u in U if not u["nv2025"]), "| nascidos vivos:", f"{sum(u['nv2025'] for u in U):,}",
      "| partos (Anexo):", f"{sum(u['partosPortaria'] for u in U):,}", "| partos SIH (passo 14a):", f"{sum(u['partosSih2025'] for u in U):,}")
print("  famílias:", {f[1]: sum(1 for u in U if f[0] in u["familias"]) for f in FAMILIAS})
print("  códigos de habilitação sem descrição:", [k for k, v in saida["habilitacoes"].items() if not v], "| leitos sem nome:", [k for k, v in saida["leitosCatalogo"].items() if not v[0]])
