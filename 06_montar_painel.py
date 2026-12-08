# -*- coding: utf-8 -*-
"""Passo 06 - Monta o painel (index.html, arquivo único) a partir de base/nv_brasil_por_tipo.json e painel_base.html.

Os dados vão embutidos no HTML, já agregados por período, UF, tipo de estabelecimento (públicos, mistos, privados) e
faixa de volume de nascimentos. Os dados embutidos na página são só os agregados; a seção "Buscar um estabelecimento"
lê os arquivos de estab/, gerados depois pelo passo 20.
Uso: py -3.12 06_montar_painel.py
"""
import json, os, sys
from datetime import date
import comum
from comum import PUB, MIS, PRIV
comum.utf8()

B = json.load(open(os.path.join(comum.BASE, "nv_brasil_por_tipo.json"), encoding="utf-8"))
PER = B["periodos"]; FAIXAS = B["faixas"]; TIPOS = [PUB, MIS, PRIV]
CAMPOS = ["estab", "total", "g37", "gIgn", "p1500", "p2500", "ces", "viaIgn", "vag", "enf", "assIgn", "pn7", "pnIgn",
          "tri1", "triTot", "triIgn", "apg06", "apgTot", "apgNI"] + [f"r{g}" for g in range(1, 6)] + [f"rc{g}" for g in range(1, 6)]          + ["mat", "fet", "neo", "np"] + ["obst", "mParto", "mAborto", "mInterc", "amiu", "curet", "acPt", "acPc", "acVt", "acVc", "acCt", "acCc",
                                          "permS", "permN", "permVs", "permVn", "permCs", "permCn", "neoI", "neoUti"]                       # óbitos maternos, fetais, neonatais (0 a 27 dias) e neonatais precoces (0 a 6)
# mortalidade (passo 10): mesmas chaves do agregado de nascimentos; período sem os óbitos tabulados fica com zeros e é
# marcado em semMortalidade, para o painel não mostrar taxa zero
MORT = json.load(open(os.path.join(comum.BASE, "mortalidade_brasil_por_tipo.json"), encoding="utf-8"))["agregado"]     if os.path.exists(os.path.join(comum.BASE, "mortalidade_brasil_por_tipo.json")) else {}

# internação (passo 13): mesmas chaves; período sem a tabulação do SIH é marcado em semInternacao
_arq_int = os.path.join(comum.BASE, "internacao_brasil_por_tipo.json")
INTERN = json.load(open(_arq_int, encoding="utf-8"))["agregado"] if os.path.exists(_arq_int) else {}
CH_INT = ["obst", "mot_Parto", "mot_Aborto", "mot_Intercorrências Clínicas", "amiu", "curet_pos", "ac_parto_t", "ac_parto_c", "ac_pv_t", "ac_pv_c",
          "ac_ces_t", "ac_ces_c", "perm_s_geral", "perm_n_geral", "perm_s_pv", "perm_n_pv", "perm_s_ces", "perm_n_ces", "neo", "neo_utin"]

def celula(v):
    g, p, via, a, pn, tr, ap = v["gestacao"], v["peso"], v["via"], v["assistencia"], v["prenatal"], v["trimestre"], v["apgar"]
    lin = [v["estab"], v["total"],
           sum(g.get(x, 0) for x in ("Menos 22", "22 a 27", "28 a 31", "32 a 36")), g.get("N Inf", 0),
           v["p1500"], sum(p.get(x, 0) for x in ("0g a 999g", "1000g a 1499g", "1500g a 2499g")),
           via.get("Cesarea", 0), via.get("Ignorado", 0), sum(a.values()), a.get("Enferm/Obstetriz", 0), a.get("Ignorado", 0),
           pn.get("7 e + consultas", 0), pn.get("Ignorado", 0),
           tr.get("Primeiro Trimestre", 0), sum(tr.values()), tr.get("Ignorado", 0),
           ap.get("0 a 3", 0) + ap.get("4 a 6", 0), sum(ap.values()), ap.get("N Inf", 0) + ap.get("Ign", 0)]
    lin += [v["robson"].get(f"Grupo {n}", 0) for n in range(1, 6)] + [v["robson_ces"].get(f"Grupo {n}", 0) for n in range(1, 6)]
    assert sum(a.values()) == via.get("Parto Vaginal", 0), "partos vaginais diferentes entre via e assistência"
    assert v["p1500"] == p.get("0g a 999g", 0) + p.get("1000g a 1499g", 0), "menos de 1500 g diferente entre os dois campos"
    return lin

cel = {}
for per in PER:
    d = {}
    for k, v in B["agregado"][per].items():
        uf, tp, fx = k.split("|")
        if tp not in TIPOS: continue                        # não identificado e fora de estabelecimento ficam fora
        m = MORT.get(per, {}).get(k)
        if per in MORT:
            assert m is not None and m["nv"] == v["total"] and m["estab"] == v["estab"], f"mortalidade e nascimentos diferentes em {per} {k}"
        it = INTERN.get(per, {}).get(k)
        if per in INTERN:
            assert it is not None and it["nv"] == v["total"] and it["estab"] == v["estab"], f"internação e nascimentos diferentes em {per} {k}"
        d[f"{uf}|{TIPOS.index(tp)}|{FAIXAS.index(fx)}"] = (celula(v) + ([m["mat"], m["fet"], m["neo"], m["np"]] if m else [0, 0, 0, 0])
                                                          + [(it or {}).get(x, 0) for x in CH_INT])
    cel[per] = d

# 01/12/2026 (coordenação): filtro por região, estado, macrorregião e região de saúde. As células do painel descem a
# macrorregião e região de saúde (passos 03, 10 e 13, arquivos *_regioes_saude.json); a soma delas por UF tem de ser
# igual ao agregado por UF montado acima, que é o conferido contra os painéis das unidades acompanhadas.
def _rs(nome):
    arq = os.path.join(comum.BASE, nome)
    return json.load(open(arq, encoding="utf-8")) if os.path.exists(arq) else {"agregado": {}}
BRS = _rs("nv_regioes_saude.json"); MRS = _rs("mortalidade_regioes_saude.json")["agregado"]; IRS = _rs("internacao_regioes_saude.json")["agregado"]
unid = sorted({tuple(k.split("|")[:3]) for per in PER for k in BRS["agregado"][per] if k.split("|")[3] in TIPOS},
              key=lambda u: (comum.SIGLA_COD[u[0]], u[1], u[2]))
IDX = {u: i for i, u in enumerate(unid)}
cel_rs = {}
for per in PER:
    linhas = []; confere = {}
    for k, v in BRS["agregado"][per].items():
        uf, mac, rs, tp, fx = k.split("|")
        if tp not in TIPOS: continue
        m = MRS.get(per, {}).get(k); it = IRS.get(per, {}).get(k)
        if per in MRS: assert m is not None and m["nv"] == v["total"] and m["estab"] == v["estab"], f"mortalidade e nascimentos diferentes em {per} {k}"
        if per in IRS: assert it is not None and it["nv"] == v["total"] and it["estab"] == v["estab"], f"internação e nascimentos diferentes em {per} {k}"
        vals = celula(v) + ([m["mat"], m["fet"], m["neo"], m["np"]] if m else [0, 0, 0, 0]) + [(it or {}).get(x, 0) for x in CH_INT]
        ch = f"{uf}|{TIPOS.index(tp)}|{FAIXAS.index(fx)}"
        confere[ch] = [a + b for a, b in zip(confere.get(ch, [0] * len(vals)), vals)]
        while vals and vals[-1] == 0: vals.pop()               # zeros do fim da linha não vão para a página
        linhas.append([IDX[(uf, mac, rs)], TIPOS.index(tp), FAIXAS.index(fx)] + vals)
    assert confere == cel[per], f"{per}: a soma por macrorregião e região de saúde difere do agregado por UF"
    cel_rs[per] = sorted(linhas)
usados_mac = {u[1] for u in unid}; usados_rs = {u[2] for u in unid}

ult = PER[-1]
periodo_txt = (f"{PER[0]} a {PER[-2]} e janeiro a junho de {ult[:4]}" if ult.endswith("S1") else f"{PER[0]} a {ult}")
DADOS = {
    "periodos": PER, "rotulos": [comum.rotulo(p) for p in PER], "periodoTexto": periodo_txt, "campos": CAMPOS, "faixas": FAIXAS,
    "ufs": [[v[0], v[1], comum.REGIAO[k[0]]] for k, v in sorted(comum.UF.items(), key=lambda kv: kv[1][1])],
    "fonte": ("Fonte: Ministério da Saúde, SINASC (nascidos vivos por estabelecimento de ocorrência), SIM (óbitos por estabelecimento "
              "de ocorrência), SIH/SUS (internações pagas pelo SUS) e CNES (natureza jurídica e leitos). "
              + (f"Dados de {ult[:4]} de janeiro a junho, preliminares. " if ult.endswith("S1") else "")
              + f"Tabulação de {date.today().strftime('%d/%m/%Y')}."),
    "semMortalidade": [p for p in PER if p not in MORT],
    "semInternacao": [p for p in PER if p not in INTERN],
    "unid": [list(u) for u in unid],                           # [UF, macrorregião, região de saúde]
    "macros": {k: v for k, v in BRS["macros"].items() if k in usados_mac},
    "regioesSaude": {k: v for k, v in BRS["regioes"].items() if k in usados_rs},
    "c": cel_rs,                                               # por período: [unidade, tipo, faixa, valores...]
}
base = open(os.path.join(comum.PROJ, "painel_base.html"), encoding="utf-8").read()
assert base.count("/*DADOS*/null") == 1
html = base.replace("/*DADOS*/null", json.dumps(DADOS, ensure_ascii=False, separators=(",", ":")))
# identidade visual da família de painéis: logomarcas institucionais e foto do cabeçalho embutidas, para a página
# continuar sendo um arquivo único (os mesmos arquivos do painel de Nascimentos)
import base64
b64 = lambda nome: base64.b64encode(open(os.path.join(comum.PROJ, nome), "rb").read()).decode("ascii")
assert html.count('src="logos_institucionais.png"') == 2 and html.count("\n:root{\n") == 1
html = html.replace('src="logos_institucionais.png"', 'src="data:image/png;base64,' + b64("logos_institucionais.png") + '"')
html = html.replace("\n:root{\n", "\n:root{\n  --foto-hero:url('data:image/jpeg;base64," + b64("foto_hero.jpg") + "');\n", 1)
dst = os.path.join(comum.PROJ, "index.html")
open(dst, "w", encoding="utf-8", newline="\n").write(html)
print(f"gerado {dst} ({os.path.getsize(dst) // 1024} KB) | períodos: {PER[0]} a {PER[-1]} | células: {sum(len(d) for d in cel_rs.values()):,} | unidades territoriais: {len(unid)}")

# 07/12/2026 (coordenação): botão "Dicionário de dados" e instalação como aplicativo
# - o dicionário é a Apostila dos Dicionários de Dados em vigor, copiada do repositório Indicadores_Brasil
import shutil
_apostila = os.path.join(comum.DOC, "Página principal", "docs", "apostila", "Apostila_Dicionarios_de_Dados_Paineis_Maternidades.pdf")
os.makedirs(os.path.join(comum.PROJ, "docs"), exist_ok=True)
assert os.path.exists(_apostila), "apostila dos dicionários não encontrada em Página principal/docs/apostila"
shutil.copy2(_apostila, os.path.join(comum.PROJ, "docs", os.path.basename(_apostila)))
assert html.count('href="docs/' + os.path.basename(_apostila) + '"') == 1, "o botão do dicionário não aponta para o arquivo copiado"
# - service worker com a versão do dia, para o aplicativo instalado renovar a cópia a cada publicação
_sw = open(os.path.join(comum.PROJ, "sw_base.js"), encoding="utf-8").read()
assert _sw.count("__VERSAO__") == 1
open(os.path.join(comum.PROJ, "sw.js"), "w", encoding="utf-8", newline="\n").write(_sw.replace("__VERSAO__", f"{date.today().isoformat()}-{len(html)}"))
for _a in ("manifest.webmanifest", "icons/maos-192.png", "icons/maos-512.png", "icons/maos-maskable-512.png"):
    assert os.path.exists(os.path.join(comum.PROJ, _a)), f"arquivo do aplicativo ausente: {_a}"
print("dicionário de dados copiado para docs/ | sw.js gravado")
