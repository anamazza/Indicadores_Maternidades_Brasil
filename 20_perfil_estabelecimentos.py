# -*- coding: utf-8 -*-
"""Passo 20 - Perfil dos estabelecimentos: busca por nome, município ou CNES e tabelas de cada estabelecimento.

Pedido da coordenação de 07/12/2026. É uma página SEPARADA do painel público, em pasta e endereço próprios, de uso
interno (o link fica só com a coordenação): o painel público continua sem dado de estabelecimento individual.

Usa as mesmas bases por estabelecimento dos passos 03, 08 e 11 e as MESMAS fórmulas do painel (o bloco de indicadores
é copiado de painel_base.html na montagem). Antes de gravar, confere que a soma dos estabelecimentos, por região de
saúde, tipo e faixa de volume, é igual às células do painel publicado (index.html), em todos os períodos.

Saída, em Documentos/Perfil_Estabelecimentos_Brasil: index.html, dados/<UF>.json (um por estado, carregado sob
demanda), manifest.webmanifest, sw.js e icons/ (aplicativo instalável).
Uso: py -3.12 20_perfil_estabelecimentos.py
"""
import base64, collections, json, os, re, shutil, struct, sys, zipfile
from datetime import date
import comum
from comum import PUB, MIS, PRIV
comum.utf8()

B = lambda n: os.path.join(comum.BASE, n)
DEST = os.path.join(comum.DOC, "Perfil_Estabelecimentos_Brasil")
AUX = os.path.join(comum.EXTRACAO_SIH, "dados", "brutos", "cnes_aux", "TAB_CNES_2609")   # tabelas do CNES, competência 09/2026
IBGE_ZIP = os.path.join(comum.DOC, "Malhas", "BR_Municipios_2024.zip")
PER = comum.TODOS_PERIODOS
TIPOS = [PUB, MIS, PRIV]
CH_INT = ["obst", "mot_Parto", "mot_Aborto", "mot_Intercorrências Clínicas", "amiu", "curet_pos", "ac_parto_t", "ac_parto_c", "ac_pv_t", "ac_pv_c",
          "ac_ces_t", "ac_ces_c", "perm_s_geral", "perm_n_geral", "perm_s_pv", "perm_n_pv", "perm_s_ces", "perm_n_ces", "neo", "neo_utin"]

def vetor_nv(v):
    """Os mesmos campos da função celula() do passo 06, para um estabelecimento (estab = 1)."""
    g, p, via, a, pn, tr, ap = v["gestacao"], v["peso"], v["via"], v["assistencia"], v["prenatal"], v["trimestre"], v["apgar"]
    lin = [1, v["total"],
           sum(g.get(x, 0) for x in ("Menos 22", "22 a 27", "28 a 31", "32 a 36")), g.get("N Inf", 0),
           v["p1500"], sum(p.get(x, 0) for x in ("0g a 999g", "1000g a 1499g", "1500g a 2499g")),
           via.get("Cesarea", 0), via.get("Ignorado", 0), sum(a.values()), a.get("Enferm/Obstetriz", 0), a.get("Ignorado", 0),
           pn.get("7 e + consultas", 0), pn.get("Ignorado", 0),
           tr.get("Primeiro Trimestre", 0), sum(tr.values()), tr.get("Ignorado", 0),
           ap.get("0 a 3", 0) + ap.get("4 a 6", 0), sum(ap.values()), ap.get("N Inf", 0) + ap.get("Ign", 0)]
    return lin + [v["robson"].get(f"Grupo {n}", 0) for n in range(1, 6)] + [v["robson_ces"].get(f"Grupo {n}", 0) for n in range(1, 6)]

def registros_dbf(dados, pedidos, cod="latin-1"):
    nreg, tam_cab, tam_reg = struct.unpack("<IHH", dados[4:12]); campos = {}; p = 32; desloc = 1
    while p < tam_cab - 1 and dados[p] not in (0x0D, 0x00):
        nome = dados[p:p + 11].split(b"\x00")[0].decode("latin-1"); tam = dados[p + 16]
        if nome in pedidos: campos[nome] = (desloc, desloc + tam)
        desloc += tam; p += 32
    for i in range(nreg):
        b = tam_cab + i * tam_reg
        if dados[b:b + 1] == b"*": continue
        yield {k: dados[b + a:b + z].decode(cod, "replace").strip() for k, (a, z) in campos.items()}

# ------------------------------------------------------------------ painel publicado (para a conferência)
html_painel = open(os.path.join(comum.PROJ, "index.html"), encoding="utf-8").read()
PAINEL = json.JSONDecoder().raw_decode(html_painel, html_painel.index("const DADOS = ") + len("const DADOS = "))[0]
CAMPOS = PAINEL["campos"]; FAIXAS = PAINEL["faixas"]
assert PAINEL["periodos"] == PER, "os períodos do painel publicado diferem dos do projeto"

# ------------------------------------------------------------------ vetores por estabelecimento e período
T = json.load(open(B("tipo_por_estabelecimento.json"), encoding="utf-8"))
est = collections.defaultdict(dict)        # cnes -> período -> [tipo, faixa, valores...]
info = {}                                  # cnes -> dados do último período com nascidos vivos
for pi, per in enumerate(PER):
    nv = json.load(open(B(f"nv_todos_estab_{per}.json"), encoding="utf-8"))["estabelecimentos"]
    sim = json.load(open(B(f"sim_todos_estab_{per}.json"), encoding="utf-8"))["estabelecimentos"]
    sih = json.load(open(B(f"sih_todos_estab_{per}.json"), encoding="utf-8"))["estabelecimentos"]
    soma = collections.defaultdict(lambda: [0] * len(CAMPOS))
    for c, t in T[per].items():
        m = sim.get(c, {}); it = sih.get(c, {})
        vals = vetor_nv(nv[c]) + [m.get(k, 0) for k in ("mat", "fet", "neo", "np")] + [it.get(k, 0) for k in CH_INT]
        assert len(vals) == len(CAMPOS) and vals[1] == t["nv"], (per, c)
        tp = TIPOS.index(t["tipo"]) if t["tipo"] in TIPOS else 3
        fx = FAIXAS.index(t["faixa"])
        if tp < 3 and t["uf"] != "??":
            ch = (t["uf"], t["macro"], t["rs"], tp, fx); soma[ch] = [a + b for a, b in zip(soma[ch], vals)]
        v = vals[:]
        while v and v[-1] == 0: v.pop()
        est[c][pi] = [tp, fx] + v
        ant = info.get(c, {})
        info[c] = {"uf": t["uf"], "mun": t["municipio"], "macro": t["macro"], "rs": t["rs"], "tipo": tp, "nv": t["nv"], "per": pi,
                   # na lista da busca, o número de nascidos vivos é o do último ano completo; o semestre só quando não há ano completo
                   "nvAno": ant.get("nvAno") if per.endswith("S1") and "nvAno" in ant else t["nv"],
                   "perAno": ant.get("perAno") if per.endswith("S1") and "nvAno" in ant else pi}
    # conferência: a soma dos estabelecimentos é igual a cada célula do painel publicado
    esperado = {}
    for l in PAINEL["c"][per]:
        u = PAINEL["unid"][l[0]]; esperado[(u[0], u[1], u[2], l[1], l[2])] = l[3:] + [0] * (len(CAMPOS) - len(l) + 3)
    assert set(esperado) == set(soma), (per, len(esperado), len(soma))
    dif = [k for k in esperado if esperado[k] != soma[k]]
    assert not dif, f"{per}: {len(dif)} células diferentes do painel publicado, por exemplo {dif[0]}"
    print(f"{per}: {len(T[per]):,} estabelecimentos | {len(esperado):,} células iguais às do painel publicado")

# ------------------------------------------------------------------ nomes dos estabelecimentos e dos municípios
nome = {}
for arq in ("cnes_cadastro_api_todos.json", "cnes_cadastro_2025.json"):            # o cadastro de 2025 prevalece
    for c, v in json.load(open(B(arq), encoding="utf-8")).items():
        if v.get("nome"): nome[c] = v["nome"].strip()
faltam = set(est) - set(nome); do_geral = 0
if faltam:                                                                          # cadastro geral do CNES (inclui desativados)
    for r in registros_dbf(open(os.path.join(AUX, "CADGERBR.dbf"), "rb").read(), ("CNES", "FANTASIA")):
        if r["CNES"] in faltam and r["FANTASIA"]: nome[r["CNES"]] = r["FANTASIA"]; do_geral += 1
nome_mun = {r["CD_MUN"][:6]: r["NM_MUN"] for r in registros_dbf(zipfile.ZipFile(IBGE_ZIP).read("BR_Municipios_2024.dbf"), ("CD_MUN", "NM_MUN"), "utf-8")}
sem_nome = [c for c in est if c not in nome]
print(f"estabelecimentos na série: {len(est):,} | nome pelo cadastro geral do CNES: {do_geral:,} | sem nome em nenhum cadastro: {len(sem_nome):,}")

# ------------------------------------------------------------------ arquivos
_, NOMES_MAC, NOMES_RS = comum.territorio_saude()
os.makedirs(os.path.join(DEST, "dados"), exist_ok=True)
por_uf = collections.defaultdict(dict); indice = []; fora = 0
for c, per_v in est.items():
    i = info[c]
    if i["uf"] == "??": fora += 1; continue
    por_uf[i["uf"]][c] = {"mun": i["mun"], "mac": i["macro"], "rs": i["rs"], "p": {str(k): v for k, v in per_v.items()}}
    indice.append([c, nome.get(c, ""), i["mun"], i["uf"], i["tipo"], i["nvAno"], min(per_v), max(per_v), i["perAno"]])
indice.sort(key=lambda r: (r[3], -r[5]))
for antigo in os.listdir(os.path.join(DEST, "dados")): os.remove(os.path.join(DEST, "dados", antigo))
tam = {}
for uf, d in por_uf.items():
    arq = os.path.join(DEST, "dados", uf + ".json")
    json.dump(d, open(arq, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":")); tam[uf] = os.path.getsize(arq)
ult = PER[-1]
periodo_txt = f"{PER[0]} a {PER[-2]} e janeiro a junho de {ult[:4]}" if ult.endswith("S1") else f"{PER[0]} a {ult}"
usados_mun = {r[2] for r in indice}; usados_mac = {v["mac"] for d in por_uf.values() for v in d.values()}; usados_rs = {v["rs"] for d in por_uf.values() for v in d.values()}
META = {"periodos": PER, "rotulos": [comum.rotulo(p) for p in PER], "periodoTexto": periodo_txt, "campos": CAMPOS, "faixas": FAIXAS,
        "tipos": ["Público", "Misto", "Privado", "Não identificado"],
        "ufs": [[v[0], v[1]] for _, v in sorted(comum.UF.items(), key=lambda kv: kv[1][1])],
        "municipios": {m: nome_mun.get(m, m) for m in usados_mun}, "macros": {k: v for k, v in NOMES_MAC.items() if k in usados_mac},
        "regioes": {k: v for k, v in NOMES_RS.items() if k in usados_rs},
        "fonte": PAINEL["fonte"].split(" Tabulação")[0] + f" Tabulação de {date.today().strftime('%d/%m/%Y')}.", "geradoEm": date.today().isoformat()}

base_painel = open(os.path.join(comum.PROJ, "painel_base.html"), encoding="utf-8").read()
estilo = base_painel[base_painel.index("<style>") + len("<style>"): base_painel.index("</style>")]
bloco = base_painel[base_painel.index("const ICO = "): base_painel.index("const VOLS = ")]          # ícones, tipos, eixos e indicadores: as fórmulas do painel
assert "const INDS = [" in bloco and "DADOS" not in bloco
html = open(os.path.join(comum.PROJ, "estabelecimentos_base.html"), encoding="utf-8").read()
for marca, conteudo in (("/*ESTILO_PAINEL*/", estilo), ("/*BLOCO_INDS*/", bloco),
                        ("/*META*/null", json.dumps(META, ensure_ascii=False, separators=(",", ":"))),
                        ("/*INDICE*/null", json.dumps(indice, ensure_ascii=False, separators=(",", ":")))):
    assert html.count(marca) == 1, marca
    html = html.replace(marca, conteudo)
b64 = lambda n: base64.b64encode(open(os.path.join(comum.PROJ, n), "rb").read()).decode("ascii")
assert html.count('src="logos_institucionais.png"') == 1 and html.count("\n:root{\n") == 1
html = html.replace('src="logos_institucionais.png"', 'src="data:image/png;base64,' + b64("logos_institucionais.png") + '"')
html = html.replace("\n:root{\n", "\n:root{\n  --foto-hero:url('data:image/jpeg;base64," + b64("foto_hero.jpg") + "');\n", 1)
open(os.path.join(DEST, "index.html"), "w", encoding="utf-8", newline="\n").write(html)
# aplicativo instalável: manifesto, ícones e serviço de cópia offline
os.makedirs(os.path.join(DEST, "icons"), exist_ok=True)
for a in os.listdir(os.path.join(comum.PROJ, "icons")): shutil.copy2(os.path.join(comum.PROJ, "icons", a), os.path.join(DEST, "icons", a))
for a in ("maos-512.png", "maos-maskable-512.png"): shutil.copy2(os.path.join(comum.PROJ, "estabelecimentos_app", a), os.path.join(DEST, "icons", a))
for a in ("manifest.webmanifest", "sw.js"):
    txt = open(os.path.join(comum.PROJ, "estabelecimentos_app", a), encoding="utf-8").read().replace("__VERSAO__", date.today().strftime("%Y%m%d") + "-" + str(len(html)))
    open(os.path.join(DEST, a), "w", encoding="utf-8", newline="\n").write(txt)
open(os.path.join(DEST, ".nojekyll"), "w").close()
print(f"gravado {DEST}: index.html {os.path.getsize(os.path.join(DEST, 'index.html')) // 1024} KB | {len(indice):,} estabelecimentos no índice "
      f"({fora} sem UF ficaram fora) | dados por UF: {sum(tam.values()) // 1024:,} KB em {len(tam)} arquivos (maior: {max(tam, key=tam.get)} {max(tam.values()) // 1024} KB)")
