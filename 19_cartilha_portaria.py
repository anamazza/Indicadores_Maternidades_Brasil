# -*- coding: utf-8 -*-
"""Passo 19 - Cartilha (PDF) das maternidades do Anexo da Portaria GM/MS nº 12.515/2026: uma unidade por página, com
identificação e endereço, números principais, perfil, trajetória nos registros oficiais (com o gráfico dos nascidos
vivos de 2016 a 2025), habilitações, leitos e o que o Anexo destina. O índice tem link para cada unidade e cada página
tem o link de volta; o PDF leva marcadores por estado e por unidade.

Pedido de 01/12/2026: formato de cartilha, com link no índice para cada unidade. Todo o conteúdo vem dos registros (CNES,
SINASC, SIH/SUS e Anexo da Portaria); a história institucional das entidades não está nessas bases.

Lê base/perfil_portaria_12515.json (passo 16, com o endereço do passo 16a). Monta uma página HTML e a imprime em PDF com o
Chrome, em duas passadas (a segunda põe no índice a página de cada unidade). Uso: py -3.12 19_cartilha_portaria.py
Saída (fora do repositório): saida/Cartilha_maternidades_Portaria_12515.pdf  e  .html
"""
import base64, html, json, os, re, subprocess, sys, unicodedata
from datetime import date
import comum
comum.utf8()
P = json.load(open(os.path.join(comum.BASE, "perfil_portaria_12515.json"), encoding="utf-8"))
U = P["unidades"]; FAM = P["familias"]; COMP = P["competenciaCnes"]; CAT = P["leitosCatalogo"]; DS_HAB = P["habilitacoes"]
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"]
COMP_TXT = MESES[int(COMP[5:]) - 1] + " de " + COMP[:4]
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
NOME_UF = {v[0]: v[1] for v in comum.UF.values()}; REG_UF = {v[0]: comum.REGIAO[k[0]] for k, v in comum.UF.items()}
ANOS = [str(a) for a in range(2016, 2026)]
e = html.escape
n = lambda v: f"{v:,}".replace(",", ".")
rs = lambda v: "R$ " + f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
pl = lambda q, s, p: f"{n(q)} {s if q == 1 else p}"
mes_ano = lambda c: f"{c[4:6]}/{c[:4]}" if len(c) >= 6 and c[:6].isdigit() else ""
mes_extenso = lambda c: f"{MESES[int(c[4:6]) - 1]} de {c[:4]}" if len(c) >= 6 and c[:6].isdigit() and 1 <= int(c[4:6]) <= 12 else mes_ano(c)
sem_acento = lambda s: unicodedata.normalize("NFD", s).encode("ascii", "ignore").decode().lower()
b64 = lambda nome: base64.b64encode(open(os.path.join(comum.PROJ, nome), "rb").read()).decode("ascii")
def lista_txt(xs):
    xs = [x for x in xs if x]
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " e " + xs[-1] if xs else ""
ICO = lambda p: f'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{p}</svg>'
I_PERFIL = ICO('<path d="M3 21V8l9-5 9 5v13"/><path d="M3 21h18"/><path d="M12 10v6M9 13h6"/>')
I_TRAJ = ICO('<path d="M3 3v18h18"/><path d="M7 15l4-5 3 3 5-7"/>')
I_HAB = ICO('<path d="M12 3l2.6 2.1 3.3-.3.9 3.2 2.9 1.6-1.4 3 1.4 3-2.9 1.6-.9 3.2-3.3-.3L12 21l-2.6-2.1-3.3.3-.9-3.2-2.9-1.6 1.4-3-1.4-3 2.9-1.6.9-3.2 3.3.3z"/><path d="M9 12l2 2 4-4"/>')
I_LEITO = ICO('<path d="M3 18V8M3 14h18v4M21 14v-2a3 3 0 0 0-3-3h-7v5"/><circle cx="7" cy="11" r="1.6"/>')
I_PORT = ICO('<path d="M6 3h9l4 4v14H6z"/><path d="M15 3v4h4"/><path d="M9 12h7M9 16h7"/>')

TIPO_TXT = {"HOSPITAL GERAL": "Hospital geral", "HOSPITAL ESPECIALIZADO": "Hospital especializado", "HOSPITAL/DIA - ISOLADO": "Hospital-dia"}
NAT_TXT = {"3999": "associação privada", "3069": "fundação privada", "3301": "organização social", "3077": "serviço social autônomo", "3131": "entidade sindical"}
CATEG = {"ESPEC - CIRURGICO": "Cirúrgicos", "ESPEC - CLINICO": "Clínicos", "OBSTETRICO": "Obstétricos", "PEDIATRICO": "Pediátricos",
         "COMPLEMENTAR": "Complementares (UTI e cuid. intermediários)", "OUTRAS ESPECIALIDADES": "Outras especialidades", "HOSPITAL DIA": "Hospital-dia"}
CATEG_COD = {"80": "COMPLEMENTAR", "74": "COMPLEMENTAR", "77": "COMPLEMENTAR", "88": "ESPEC - CIRURGICO", "89": "ESPEC - CIRURGICO"}
DETALHE = [("Obstetrícia cirúrgica", ["10"]), ("Obstetrícia clínica", ["43"]), ("UTI neonatal", ["80", "81", "82"]), ("Unidade intermediária neonatal", ["65"]),
           ("UCINCo", ["92"]), ("UCINCa (Canguru)", ["93"]), ("Neonatologia (clínica)", ["41"]), ("UTI adulto", ["74", "75", "76"]), ("UTI pediátrica", ["77", "78", "79"])]
FAM_TXT = [("hgpar", "referência à gestação de alto risco (HGPAR)"), ("utin", "UTI neonatal"), ("ucinco", "cuidados intermediários neonatais convencionais (UCINCo)"),
           ("ucinca", "cuidados intermediários neonatais canguru (UCINCa)"), ("hac", "Hospital Amigo da Criança"), ("casa", "Casa da Gestante, Bebê e Puérpera"),
           ("cpn", "Centro de Parto Normal")]
ROT_FAM = {"hgpar": "Alto risco (HGPAR)", "utin": "UTI neonatal", "ucinco": "UCINCo", "ucinca": "Canguru (UCINCa)", "utiped": "UTI pediátrica", "utia": "UTI adulto",
           "hac": "Amigo da Criança", "casa": "Casa da Gestante", "cpn": "Centro de Parto Normal", "triagem": "Triagem neonatal", "laq": "Laqueadura", "vas": "Vasectomia"}
COD_FAM = {f["id"]: set(f["codigos"]) for f in FAM}
COD_MI = set().union(*COD_FAM.values())
par = lambda v, s, p: f"{pl(v[0], s, p)} ({n(v[1])} SUS)"

def grafico(u):
    """Barras dos nascidos vivos de 2016 a 2025, com o valor em cada barra."""
    vals = [u["nvSerie"].get(a, 0) for a in ANOS]; mx = max(vals) or 1
    W, H, base, topo = 520, 78, 61, 13; larg = W / len(ANOS)
    g = f'<line x1="0" x2="{W}" y1="{base}" y2="{base}" stroke="#D8E8DC"/>'
    for i, (a, v) in enumerate(zip(ANOS, vals)):
        h = (base - topo) * v / mx; x = i * larg + larg * .2; w = larg * .6
        if v: g += f'<rect x="{x:.1f}" y="{base - h:.1f}" width="{w:.1f}" height="{h:.1f}" rx="2" fill="{"#0A213D" if a == "2025" else "#279261"}"/>'
        g += f'<text x="{x + w / 2:.1f}" y="{base - h - 3:.1f}" text-anchor="middle" font-size="8.6" font-weight="700" fill="#1D3229">{n(v)}</text>'
        g += f'<text x="{x + w / 2:.1f}" y="{H - 4}" text-anchor="middle" font-size="8.4" fill="#4E6A5C">{a}</text>'
    return f'<svg class="graf" viewBox="0 0 {W} {H}" role="img">{g}</svg>'

def pagina_unidade(c, u):
    tipo = TIPO_TXT.get(u["tipoEstab"], u["tipoEstab"].capitalize() or "Estabelecimento")
    nat = NAT_TXT.get(u["natjur"], (u["natureza"] or "entidade sem fins lucrativos").lower())
    # ---- perfil
    p1 = f"{tipo} de {nat}, entidade sem fins lucrativos, com gestão {u['gestaoCnes'].lower()} no CNES. "
    p1 += f"Em {COMP_TXT} tinha {pl(u['leitosTot'][0], 'leito', 'leitos')}, {'dos quais ' + n(u['leitosTot'][1]) + ' SUS' if u['leitosTot'][1] != u['leitosTot'][0] else 'todos SUS'}. "
    mi = []
    if u["leitosObst"][0]: mi.append(par(u["leitosObst"], "leito obstétrico", "leitos obstétricos"))
    if u["utiNeo"][0]: mi.append(par(u["utiNeo"], "de UTI neonatal", "de UTI neonatal"))
    if u["uciNeo"][0]: mi.append(par(u["uciNeo"], "de cuidados intermediários neonatais", "de cuidados intermediários neonatais"))
    p1 += ("Na atenção obstétrica e neonatal, tinha " + lista_txt(mi) + ". ") if mi else "Não tinha leitos obstétricos nem neonatais no CNES. "
    faltam = [r for v, r in ((u["leitosObst"][0], "leitos obstétricos"), (u["utiNeo"][0], "UTI neonatal"), (u["uciNeo"][0], "leitos de cuidados intermediários neonatais")) if not v]
    if mi and faltam: p1 += "Não tinha " + (faltam[0] if len(faltam) < 2 else faltam[0] + " nem " + faltam[1]) + ". "
    outros = []
    if u["utiAdulto"][0]: outros.append(par(u["utiAdulto"], "leito de UTI adulto", "leitos de UTI adulto"))
    if u["utiPed"][0]: outros.append(par(u["utiPed"], "de UTI pediátrica", "de UTI pediátrica"))
    if outros: p1 += "Tinha ainda " + lista_txt(outros) + "."
    # ---- trajetória
    s = u["nvSerie"]; vals = [(a, s.get(a, 0)) for a in ANOS]; com = [(a, v) for a, v in vals if v]
    if not com: p2 = "Não tem nascidos vivos registrados no SINASC de 2016 a 2025 com este código CNES. "
    elif len(com) == 10:
        v0, v1 = vals[0][1], vals[-1][1]
        p2 = f"Teve nascidos vivos registrados no SINASC em todos os anos de 2016 a 2025: {n(v0)} em 2016 e {n(v1)} em 2025"
        if v0 >= 20 and v1 != v0: p2 += f" ({'aumento' if v1 > v0 else 'queda'} de {abs(100 * (v1 - v0) / v0):.0f}%)"
        am, vm = max(vals, key=lambda x: x[1])
        if am not in ("2016", "2025"): p2 += f"; o maior número foi {n(vm)}, em {am}"
        p2 += ". "
    else:
        (a0, v0), (a1, v1) = com[0], com[-1]
        p2 = f"Tem nascidos vivos registrados no SINASC em {len(com)} dos dez anos de 2016 a 2025"
        p2 += f": {pl(v0, 'nascido', 'nascidos')} em {a0}. " if len(com) == 1 else f"; o primeiro registro é de {a0} ({n(v0)}) e o mais recente, de {a1} ({n(v1)}). "
    if s.get("2026S1"): p2 += f"De janeiro a junho de 2026 foram {n(s['2026S1'])}. "
    pc = u["partosComp"]
    p2 += f"No SIH/SUS, teve {pl(pc['2023'], 'parto pago', 'partos pagos')} pelo SUS nas competências de 2023, {n(pc['2024'])} nas de 2024 e {n(pc['2025'])} nas de 2025. "
    ob = [(a, u["obstSusSerie"][a]) for a in ANOS if a in u["obstSusSerie"]]
    if ob:
        (a0, v0), (a1, v1) = ob[0], ob[-1]
        if a0 == a1: p2 += (f"Tinha {pl(v0, 'leito obstétrico SUS', 'leitos obstétricos SUS')} em {a0}, único ano da série em que aparece nos arquivos de leitos." if v0 else
                            f"Não tinha leito obstétrico SUS em {a0}, único ano da série em que aparece nos arquivos de leitos.") + ""
        elif len({v for _, v in ob}) == 1: p2 += f"Manteve {pl(v0, 'leito obstétrico SUS', 'leitos obstétricos SUS')} de {a0} a {a1}." if v0 else f"Não teve leito obstétrico SUS no CNES de {a0} a {a1}."
        elif v0 == v1: p2 += f"Os leitos obstétricos SUS eram {n(v0)} em {a0}, variaram no período e voltaram a {n(v1)} em {a1}."
        else: p2 += f"Os leitos obstétricos SUS eram {n(v0)} em {a0} e {n(v1)} em {a1}."
    # ---- habilitações
    desde = []
    for fid, rot in FAM_TXT:
        ini = [h[1] for h in u["habilitacoes"] if h[0] in COD_FAM[fid]]
        if ini: desde.append(f"{rot}, desde {mes_extenso(min(ini))}")
    p_hab = ("Entre as de interesse materno e infantil, tem " + "; ".join(desde) + "." if desde else
             "Não tem habilitação de alto risco, UTI neonatal, cuidados intermediários neonatais, Hospital Amigo da Criança, Casa da Gestante ou Centro de Parto Normal.")
    tags = "".join(f'<span class="tag t-{f["id"]}">{e(ROT_FAM[f["id"]])}</span>' for f in FAM if f["id"] in u["familias"])
    hs = sorted({h[0]: h for h in sorted(u["habilitacoes"], key=lambda h: h[1])}.values(), key=lambda h: (h[0] not in COD_MI, h[0]))
    habs = "; ".join(f"{e(DS_HAB.get(h[0], '') or 'código ' + h[0])} ({mes_ano(h[1])})" for h in hs)
    # ---- leitos
    cat = {}
    for k, v in u["leitos"].items():
        ch = CAT.get(k, ["", ""])[1] or CATEG_COD.get(k, "OUTRAS ESPECIALIDADES")
        x = cat.setdefault(ch, [0, 0]); x[0] += v[0]; x[1] += v[1]
    lin_cat = "".join(f"<tr><td>{CATEG[k]}</td><td>{n(cat[k][1])}</td><td>{n(cat[k][0])}</td></tr>" for k in CATEG if k in cat)
    lin_cat += f'<tr class="tot"><td>Total</td><td>{n(u["leitosTot"][1])}</td><td>{n(u["leitosTot"][0])}</td></tr>'
    det = [(rot, sum(u["leitos"][k][1] for k in cods if k in u["leitos"]), sum(u["leitos"][k][0] for k in cods if k in u["leitos"])) for rot, cods in DETALHE]
    lin_det = "".join(f"<tr><td>{rot}</td><td>{n(a)}</td><td>{n(b)}</td></tr>" for rot, a, b in det if b or a) or '<tr><td colspan="3">Sem leitos obstétricos, neonatais ou de UTI no CNES.</td></tr>'
    # ---- portaria
    g = [x.lower() for x in u["gestaoProducao"]]
    p3 = (f"O Anexo da Portaria considera {pl(u['partosPortaria'], 'parto', 'partos')} no SUS em 2025 e destina {rs(u['valor'])} ao estabelecimento, com repasse "
          + (f"pela gestão {g[0]}." if len(g) == 1 else f"pelas gestões {g[0]} e {g[1]}."))
    cep = u["cep"]; cep = f"{cep[:5]}-{cep[5:]}" if len(cep) == 8 else ""
    incl = u.get("inclusaoCnes", ""); incl = f"{incl[4:6]}/{incl[:4]}" if len(incl) == 8 else ""
    local = " · ".join(x for x in (f"{e(u['municipio'])} ({u['uf']})", "Região de saúde: " + e(u["regiaoSaude"].rsplit(" - ", 1)[0]) if u["regiaoSaude"] else "",
                                   "Macrorregião de saúde: " + e(u["macro"]) if u["macro"] else "") if x)
    ficha = [("CNES", c), ("Natureza jurídica", nat.capitalize()), ("Tipo", tipo), ("Gestão no CNES", u["gestaoCnes"]), ("No CNES desde", incl),
             ("Razão social", e(u["razao"])), ("Endereço", e(u["endereco"]) + (", CEP " + cep if cep else "")), ("Telefone", e(u.get("telefone", "")))]
    cards = [(n(u["partosPortaria"]), "Partos no SUS em 2025"), (n(u["nv2025"]) if u["nv2025"] else "–", "Nascidos vivos em 2025"),
             (n(u["leitosObst"][1]), "Leitos obstétricos SUS"), (f'{n(u["leitosTot"][1])} / {n(u["leitosTot"][0])}', "Leitos SUS / existentes"), (rs(u["valor"]), "Valor do Anexo")]
    return f"""<article class="un" id="u{c}">
  <div class="topo"><p class="eyebrow">Região {e(REG_UF[u["uf"]])} · {e(NOME_UF[u["uf"]])}</p><a class="volta" href="#i{u["uf"]}">Índice</a></div>
  <h2>{e(u["nome"])}</h2>
  <p class="local">{local}</p>
  <dl class="ficha">{"".join(f'<div class="{"larga" if k == "Razão social" else "quatro" if k == "Endereço" else ""}"><dt>{k}</dt><dd>{v}</dd></div>' for k, v in ficha if v)}</dl>
  <div class="cards">{"".join(f'<div class="card"><div class="num">{a}</div><div class="rot">{b}</div></div>' for a, b in cards)}</div>
  <p class="port">{I_PORT}<span>{p3}</span></p>
  <h3>{I_PERFIL}Perfil</h3><p>{p1.strip()}</p>
  <h3>{I_TRAJ}Trajetória nos registros</h3><p>{p2.strip()}</p>
  <p class="leg">Nascidos vivos por ano (SINASC)</p>{grafico(u)}
  <h3>{I_HAB}Habilitações</h3><p>{p_hab}</p>
  {('<div class="tags">' + tags + '</div>') if tags else ''}
  <p class="dados">{('<b>Vigentes no CNES (' + str(len(hs)) + '), com a competência inicial:</b> ' + habs + '.') if hs else '<b>Vigentes no CNES:</b> nenhuma.'}</p>
  <h3>{I_LEITO}Leitos</h3>
  <div class="duas"><table class="lt"><thead><tr><th>Por tipo</th><th>SUS</th><th>Existentes</th></tr></thead><tbody>{lin_cat}</tbody></table>
  <table class="lt"><thead><tr><th>Obstétricos, neonatais e UTI</th><th>SUS</th><th>Existentes</th></tr></thead><tbody>{lin_det}</tbody></table></div>
</article>"""

lista = sorted(U.items(), key=lambda kv: (comum.REGIOES.index(REG_UF[kv[1]["uf"]]), sem_acento(NOME_UF[kv[1]["uf"]]), sem_acento(kv[1]["municipio"]), kv[1]["nome"]))
ufs = []
for reg in comum.REGIOES:
    for uf in sorted({u["uf"] for u in U.values() if REG_UF[u["uf"]] == reg}, key=lambda x: sem_acento(NOME_UF[x])):
        us = [(c, u) for c, u in lista if u["uf"] == uf]
        ufs.append({"uf": uf, "reg": reg, "us": us, "n": len(us), "partos": sum(u["partosPortaria"] for _, u in us), "nv": sum(u["nv2025"] for _, u in us),
                    "valor": sum(u["valor"] for _, u in us)})
G = {"n": len(U), "partos": sum(u["partosPortaria"] for u in U.values()), "valor": sum(u["valor"] for u in U.values()), "nv": sum(u["nv2025"] for u in U.values())}

def monta(pag):
    """pag: {cnes: página} (vazio na primeira passada)."""
    pg = lambda c: pag.get(c, "000")
    ind_uf = "".join(
        (f'<tr class="reg"><td colspan="5">Região {e(x["reg"])}</td></tr>' if i == 0 or ufs[i - 1]["reg"] != x["reg"] else "") +
        f'<tr><td><a href="#i{x["uf"]}">{e(NOME_UF[x["uf"]])}</a></td><td>{n(x["n"])}</td><td>{n(x["partos"])}</td><td>{n(x["nv"])}</td><td>{pg(x["us"][0][0])}</td></tr>'
        for i, x in enumerate(ufs))
    ind_un = "".join(
        f'<div class="bloco-uf" id="i{x["uf"]}"><h4>{e(NOME_UF[x["uf"]])} <span>{pl(x["n"], "unidade", "unidades")}</span></h4><ol>' +
        "".join(f'<li><a href="#u{c}"><span class="nm">{e(u["nome"])}</span><span class="mu">{e(u["municipio"])}</span><span class="pg">{pg(c)}</span></a></li>' for c, u in x["us"]) +
        "</ol></div>" for x in ufs)
    corpo = "".join(pagina_unidade(c, u) for c, u in lista)
    return f"""<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"/>
<title>Cartilha das maternidades de entidades privadas sem fins lucrativos com partos no SUS</title>
<style>
:root{{--verde-lima:#7CB342; --verde-fiocruz:#279261; --verde-esmeralda:#1B5F51; --indigo:#0A213D; --mint:#EDF6EF; --mint-card:#F6FBF7;
  --texto:#1D3229; --texto-suave:#4E6A5C; --borda:#D8E8DC}}
@page{{size:A4 portrait; margin:13mm 15mm 14mm 15mm;
  @bottom-left{{content:"Maternidades de entidades privadas sem fins lucrativos com partos no SUS · Portaria GM/MS nº 12.515/2026"; font:7.2pt "Segoe UI",Arial,sans-serif; color:#4E6A5C}}
  @bottom-right{{content:counter(page); font:8pt "Segoe UI",Arial,sans-serif; color:#4E6A5C}}}}
@page :first{{margin:0; @bottom-left{{content:none}} @bottom-right{{content:none}}}}
*{{box-sizing:border-box; -webkit-print-color-adjust:exact; print-color-adjust:exact}}
body{{margin:0; color:var(--texto); font-family:"Segoe UI",Roboto,Arial,sans-serif; font-size:9.3pt; line-height:1.42}}
h1,h2,h3,h4{{margin:0; line-height:1.15; letter-spacing:-.015em}}
p{{margin:0 0 1.6mm}}
a{{color:inherit; text-decoration:none}}
.eyebrow{{font-size:7.2pt; font-weight:800; letter-spacing:.13em; text-transform:uppercase; color:var(--verde-fiocruz); margin:0}}
/* capa */
.capa{{height:297mm; display:flex; flex-direction:column; break-after:page}}
.hero{{flex:1; color:#F2F8F4; padding:30mm 20mm 20mm; display:flex; flex-direction:column; justify-content:center;
  background:linear-gradient(160deg, rgba(7,24,48,.97) 0%, rgba(10,33,61,.90) 48%, rgba(21,74,75,.38) 100%), url('data:image/jpeg;base64,{b64("foto_hero.jpg")}') 72% 50% / cover}}
.hero .coord{{font-size:9.5pt; font-weight:600; letter-spacing:.4px; text-transform:uppercase; line-height:1.5; max-width:115mm; color:rgba(255,255,255,.92)}}
.hero img{{width:100mm; height:auto; margin:8mm 0 26mm}}
.hero .eyebrow{{color:var(--verde-lima); font-size:8.5pt}}
.hero h1{{font-size:29pt; font-weight:800; margin-top:4mm}}
.hero p.sub{{margin-top:6mm; max-width:150mm; color:#C9DCD0; font-size:12pt}}
.capa .faixa{{display:flex; gap:4mm; padding:0 20mm; margin-top:-9mm}}
.capa .faixa .card{{flex:1 1 auto; background:#FFF; border-radius:3mm; padding:3mm 4mm; box-shadow:0 10px 28px rgba(10,33,61,.18)}}
.capa .pe{{padding:7mm 20mm 11mm; font-size:8.4pt; color:var(--texto-suave)}}
.card .num{{font-size:13pt; font-weight:800; color:var(--verde-esmeralda); letter-spacing:-.02em; white-space:nowrap}}
.card .rot{{font-size:6.4pt; font-weight:700; letter-spacing:.08em; text-transform:uppercase; color:var(--texto-suave)}}
/* páginas de texto e índice */
.sec{{break-before:page}}
.sec h2, .tit{{font-size:19pt; font-weight:800; color:var(--indigo); display:flex; align-items:center; gap:4mm; margin:.6mm 0 4mm}}
.sec h2::after, .tit::after{{content:""; flex:1; height:.9mm; border-radius:1mm; background:linear-gradient(90deg, var(--verde-fiocruz), rgba(39,146,97,.08))}}
.texto p{{text-align:justify; margin-bottom:2.6mm}} .texto b{{color:var(--indigo)}}
table{{border-collapse:collapse; width:100%}}
table.ind{{font-size:9pt}}
table.ind th{{background:var(--verde-fiocruz); color:#FFF; font-size:7.2pt; font-weight:800; text-transform:uppercase; letter-spacing:.04em; padding:1.6mm 2mm; text-align:right}}
table.ind th:first-child{{text-align:left; border-radius:2mm 0 0 0}} table.ind th:last-child{{border-radius:0 2mm 0 0}}
table.ind td{{padding:1.05mm 2mm; border-bottom:.2mm solid var(--borda); text-align:right; font-variant-numeric:tabular-nums}}
table.ind td:first-child{{text-align:left; padding-left:5mm}}
table.ind td a{{color:var(--verde-esmeralda); font-weight:700; text-decoration:underline; text-decoration-color:var(--borda)}}
table.ind tr.reg td{{background:var(--mint); font-weight:800; color:var(--indigo); padding-left:2mm; text-align:left}}
table.ind tr.tot td{{background:#DDEEE2; font-weight:800; color:var(--indigo); padding-left:2mm}}
.bloco-uf{{margin:0 0 4mm}}
.bloco-uf h4{{font-size:11pt; color:var(--indigo); border-bottom:.5mm solid var(--verde-fiocruz); padding-bottom:.8mm; margin-bottom:1.2mm; break-after:avoid}}
.bloco-uf h4 span{{font-size:7.6pt; font-weight:600; color:var(--texto-suave); margin-left:2mm}}
.bloco-uf ol{{list-style:none; margin:0; padding:0; columns:2; column-gap:7mm}}
.bloco-uf li{{break-inside:avoid; font-size:7.5pt; line-height:1.3; border-bottom:.15mm dotted var(--borda)}}
.bloco-uf li a{{display:flex; gap:2mm; align-items:baseline; padding:.55mm 0}}
.bloco-uf .nm{{flex:1; font-weight:700; color:var(--indigo)}} .bloco-uf .mu{{color:var(--texto-suave); text-align:right; max-width:34mm}}
.bloco-uf .pg{{width:7mm; text-align:right; font-weight:700; color:var(--verde-esmeralda); font-variant-numeric:tabular-nums}}
/* página da unidade */
article.un{{break-before:page}}
.topo{{display:flex; justify-content:space-between; align-items:center}}
.volta{{font-size:7.4pt; font-weight:800; color:#FFF; background:var(--verde-fiocruz); border-radius:3mm; padding:.5mm 2.6mm}}
article.un h2{{font-size:16pt; font-weight:800; color:var(--indigo); margin-top:1mm}}
.local{{font-size:8.6pt; color:var(--texto-suave); margin:1mm 0 2.4mm}}
dl.ficha{{margin:0 0 2.4mm; display:grid; grid-template-columns:repeat(5, auto); gap:1mm 5mm; background:var(--mint-card); border:.2mm solid var(--borda); border-left:1mm solid var(--verde-fiocruz); border-radius:2mm; padding:2.4mm 3.2mm}}
dl.ficha div.larga{{grid-column:1 / -1}} dl.ficha div.quatro{{grid-column:span 4}}
dl.ficha dt{{font-size:6.2pt; font-weight:800; letter-spacing:.09em; text-transform:uppercase; color:var(--texto-suave)}}
dl.ficha dd{{margin:0; font-size:8.5pt; font-weight:600; color:var(--texto)}}
.cards{{display:flex; gap:2.5mm; margin-bottom:1.6mm}}
.port{{display:flex; gap:1.8mm; align-items:flex-start; font-size:8.3pt; color:var(--indigo); background:var(--mint); border-radius:2mm; padding:1.4mm 2.6mm; margin-bottom:2.2mm; text-align:left !important}}
.port svg{{width:4.2mm; height:4.2mm; flex:none; color:var(--verde-fiocruz); margin-top:.3mm}}
.cards .card{{flex:1 1 0; background:#FFF; border:.2mm solid var(--borda); border-radius:2.4mm; padding:2.2mm 2.8mm}}
.cards .card .num{{font-size:12.5pt}}
article.un h3{{display:flex; align-items:center; gap:1.8mm; font-size:10.2pt; font-weight:800; color:var(--verde-esmeralda); margin:2.4mm 0 1mm; break-after:avoid}}
article.un h3 svg{{width:4.4mm; height:4.4mm; flex:none}}
article.un p{{text-align:justify; hyphens:auto}}
.leg{{font-size:7.2pt; font-weight:700; letter-spacing:.06em; text-transform:uppercase; color:var(--texto-suave); margin:1.6mm 0 0}}
svg.graf{{width:100%; height:auto; display:block}} svg.graf text{{font-family:inherit}}
.tags{{margin:.6mm 0 1.4mm}}
.tag{{display:inline-block; font-size:7pt; font-weight:700; border-radius:3mm; padding:.2mm 2mm; margin:0 .8mm .7mm 0; background:var(--mint); color:var(--verde-esmeralda); border:.2mm solid var(--borda)}}
.tag.t-hgpar,.tag.t-utin{{background:var(--indigo); color:#FFF; border-color:var(--indigo)}}
.tag.t-ucinco,.tag.t-ucinca,.tag.t-hac,.tag.t-casa,.tag.t-cpn{{background:var(--verde-fiocruz); color:#FFF; border-color:var(--verde-fiocruz)}}
.tag.t-laq,.tag.t-vas{{background:#FFF; color:var(--texto-suave)}}
.dados{{font-size:6.6pt; line-height:1.3; color:#33473E; text-align:left !important}}
.dados b{{color:var(--indigo)}}
.duas{{display:grid; grid-template-columns:1fr 1fr; gap:5mm; align-items:start}}
table.lt{{font-size:8pt}}
table.lt th{{background:var(--verde-fiocruz); color:#FFF; font-size:6.6pt; font-weight:800; text-transform:uppercase; letter-spacing:.04em; padding:1mm 1.6mm; text-align:right}}
table.lt th:first-child{{text-align:left; border-radius:1.6mm 0 0 0}} table.lt th:last-child{{border-radius:0 1.6mm 0 0}}
table.lt td{{padding:.55mm 1.6mm; border-bottom:.2mm solid var(--borda); text-align:right; font-variant-numeric:tabular-nums}}
table.lt td:first-child{{text-align:left}}
table.lt tr.tot td{{font-weight:800; color:var(--indigo); background:var(--mint)}}
</style></head><body>

<div class="capa">
  <div class="hero">
    <div class="coord">Coordenação de Ações Nacionais e de Cooperação em Saúde da Mulher, da Criança e do Adolescente</div>
    <img src="data:image/png;base64,{b64("logos_institucionais.png")}" alt="IFF · Fiocruz · SUS · Ministério da Saúde"/>
    <p class="eyebrow">Portaria GM/MS nº 12.515, de 19 de novembro de 2026</p>
    <h1>Maternidades de Entidades Privadas sem Fins Lucrativos com Partos no SUS</h1>
    <p class="sub">Cartilha das {n(G["n"])} unidades do Anexo da Portaria: quem são, onde ficam, trajetória nos registros oficiais, leitos e habilitações.</p>
  </div>
  <div class="faixa">{"".join(f'<div class="card"><div class="num">{a}</div><div class="rot">{b}</div></div>' for a, b in ((n(G["n"]), "Unidades"), (n(G["partos"]), "Partos no SUS em 2025"), (n(G["nv"]), "Nascidos vivos em 2025"), (rs(G["valor"]), "Valor distribuído")))}</div>
  <div class="pe">Fontes: Anexo da Portaria (Diário Oficial da União de 23/11/2026), CNES de {COMP_TXT} e cadastro atual, SINASC de 2016 a 2026 e SIH/SUS de 2023 a 2025. Elaborado em {date.today().strftime('%d/%m/%Y')}.</div>
</div>

<div class="sec texto" style="break-before:auto">
  <p class="eyebrow">Apresentação</p><h2>Como usar esta cartilha</h2>
  <p>A Portaria GM/MS nº 12.515/2026 distribui {rs(G["valor"])} a {n(G["n"])} maternidades de entidades privadas sem fins lucrativos que realizaram partos no SUS em 2025. Esta cartilha traz uma página para cada uma delas, por região e estado, em ordem alfabética de município.</p>
  <p><b>Como navegar.</b> No índice, o nome de cada estado e de cada unidade leva à página correspondente. No alto de cada página, o botão Índice volta à lista do estado. O arquivo também tem marcadores por estado e por unidade.</p>
  <p><b>O que cada página traz.</b> Identificação e endereço; cinco números principais e o que o Anexo da Portaria destina; o perfil da unidade no CNES em {COMP_TXT}; a trajetória nos registros oficiais, com o gráfico dos nascidos vivos de 2016 a 2025; as habilitações; e os leitos.</p>
  <p><b>Limite.</b> A trajetória é a que os sistemas de informação registram. A história institucional de cada entidade, como a data de fundação, não consta dessas bases e não foi incluída.</p>
  <p><b>Nomes e endereço.</b> O nome do estabelecimento, a razão social e as habilitações aparecem como estão no cadastro do CNES. O endereço e o telefone são os do cadastro atual do CNES. O município tem o nome do IBGE; a região e a macrorregião de saúde são as da base territorial do DATASUS de junho de 2026.</p>
  <p><b>Nascidos vivos.</b> SINASC, por estabelecimento de ocorrência: todos os nascimentos da unidade, pagos ou não pelo SUS. 2025 e 2026 são dados preliminares e 2026 vai de janeiro a junho.</p>
  <p><b>Partos pagos pelo SUS.</b> AIH com procedimento principal de parto, contadas pela competência de processamento. Para 2025, é a quantidade do Anexo: a leitura dos arquivos do SIH/SUS reproduz a quantidade das {n(G["n"])} unidades.</p>
  <p><b>Leitos.</b> Leitos SUS e existentes no CNES de {COMP_TXT}. UTI neonatal reúne os tipos I, II e III. Na trajetória, o número de leitos obstétricos SUS de cada ano é o maior do ano.</p>
  <p><b>Habilitações.</b> Habilitações vigentes no CNES de {COMP_TXT}; a data é a competência inicial do registro vigente. As etiquetas destacam doze grupos de interesse materno e infantil.</p>
  <p><b>Gestão dupla no Anexo.</b> Duas unidades aparecem em duas linhas do Anexo, uma por gestor da produção; aqui cada uma tem uma página, com os partos e os valores somados.</p>
</div>

<div class="sec">
  <p class="eyebrow">Índice</p><h2>Estados</h2>
  <table class="ind"><thead><tr><th>Estado</th><th>Unidades</th><th>Partos no SUS em 2025</th><th>Nascidos vivos em 2025</th><th>Página</th></tr></thead>
  <tbody>{ind_uf}<tr class="tot"><td>Brasil</td><td>{n(G["n"])}</td><td>{n(G["partos"])}</td><td>{n(G["nv"])}</td><td></td></tr></tbody></table>
</div>

<div class="sec">
  <p class="eyebrow">Índice</p><h2>Unidades</h2>
  {ind_un}
</div>

{corpo}
</body></html>"""

os.makedirs(comum.SAIDA, exist_ok=True)
BASE_NOME = os.path.join(comum.SAIDA, "Cartilha_maternidades_Portaria_12515")
def imprime(pag):
    open(BASE_NOME + ".html", "w", encoding="utf-8", newline="\n").write(monta(pag))
    if os.path.exists(BASE_NOME + ".pdf"): os.remove(BASE_NOME + ".pdf")
    r = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--disable-pdf-tagging", "--print-to-pdf=" + BASE_NOME + ".pdf",
                        "file:///" + (BASE_NOME + ".html").replace("\\", "/")], capture_output=True, text=True, timeout=3000)
    # num documento grande o processo do Chrome pode voltar antes de o arquivo estar gravado: espera o PDF aparecer e parar de crescer
    import time
    tam = -1
    for _ in range(600):
        time.sleep(1)
        if os.path.exists(BASE_NOME + ".pdf"):
            novo = os.path.getsize(BASE_NOME + ".pdf")
            if novo > 0 and novo == tam: break
            tam = novo
    assert os.path.exists(BASE_NOME + ".pdf") and tam > 0, (r.returncode, r.stderr[-400:])
import pymupdf
def paginas():
    d = pymupdf.open(BASE_NOME + ".pdf"); achadas = {}
    for i, pg in enumerate(d):
        for c in re.findall(r"CNES\s+(\d{7})", pg.get_text()): achadas.setdefault(c, i + 1)
    falta = set(U) - set(achadas)
    assert not falta, sorted(falta)[:5]
    return achadas, len(d)

imprime({})
pag, total = paginas()
imprime(pag)                                               # segunda passada: índice com a página de cada unidade
pag2, total2 = paginas()
assert pag2 == pag and total2 == total, "a segunda passada mudou a paginação"
d = pymupdf.open(BASE_NOME + ".pdf")
links = sum(len([l for l in pg.get_links() if l.get("kind") in (pymupdf.LINK_GOTO, pymupdf.LINK_NAMED)]) for pg in d)
toc = [[1, "Como usar esta cartilha", 2], [1, "Índice", 3]]
for x in ufs:
    toc.append([1, NOME_UF[x["uf"]], pag[x["us"][0][0]]])
    toc += [[2, f'{u["municipio"]}: {u["nome"]}', pag[c]] for c, u in x["us"]]
d.set_toc(toc)
d.save(BASE_NOME + "_c.pdf", garbage=3, deflate=True); d.close()
os.replace(BASE_NOME + "_c.pdf", BASE_NOME + ".pdf")
duas = sum(1 for i, (c, _) in enumerate(lista[:-1]) if pag[lista[i + 1][0]] - pag[c] > 1)
print("gravado", BASE_NOME + ".pdf", os.path.getsize(BASE_NOME + ".pdf") // 1024, "KB |", total, "páginas | unidades:", len(lista), "| links internos:", links,
      "| unidades com mais de uma página:", duas)
