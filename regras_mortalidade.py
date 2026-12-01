# -*- coding: utf-8 -*-
"""Regras dos indicadores de mortalidade, copiadas SEM ALTERAÇÃO de calcula_periodo.py (gerado de
calcula_indicadores.py) do projeto Mortalidade Indicadores/Pipeline_Python, recálculo de 11/09/2026: regra do
Ministério da Saúde para óbito materno, lista brasileira de evitabilidade (LBE), idade neonatal pela diferença de
datas com alternativa pelo campo IDADE. Aqui ficam só as funções de classificação de cada registro; a contagem por
estabelecimento está no passo 08. O passo 09 confere com os indicadores publicados no painel de Mortalidade."""
import numpy as np, pandas as pd

def norm_cid(s): return s.fillna("").astype(str).str.upper().str.replace(r"[^A-Z0-9]", "", regex=True)
def int_val(s, lo, hi):
    v = pd.to_numeric(s, errors="coerce"); return v.where((v >= lo) & (v <= hi))

def tipo_materna(cb):
    c3 = cb.str[:3]; c4 = cb.str[:4]
    return np.select([
        cb.eq("A34") | cb.isin(["D392", "E230", "F53", "M830"]) | c3.eq("F53"),
        c3.isin(["B20", "B21", "B22", "B23", "B24"]),
        c4.eq("O244"),
        c3.isin(["O24", "O10", "O25", "O98", "O99", "O94"]),
        c3.eq("O95"),
        (c3 >= "O00") & (c3 <= "O08"), (c3 >= "O11") & (c3 <= "O23"), (c3 >= "O26") & (c3 <= "O92")],
        ["Direta", "Indireta", "Direta", "Indireta", "Inespecífica", "Direta", "Direta", "Direta"], default=None)

def grupo_materna(cb):
    c3 = cb.str[:3]; c4 = cb.str[:4]
    return np.select([
        (c3 >= "O00") & (c3 <= "O08"), (c3 >= "O11") & (c3 <= "O16"), c3.isin(["O20", "O44", "O45", "O46", "O67", "O72"]),
        c3.isin(["O85", "O86", "O91"]), c3.eq("O88"),
        c4.eq("O244") | ((c3 >= "O11") & (c3 <= "O23")) | ((c3 >= "O26") & (c3 <= "O92")) | cb.eq("A34") | cb.isin(["D392", "E230", "M830"]) | c3.eq("F53"),
        c4.eq("O994"), c4.eq("O995"), c3.eq("O98") | c3.isin(["B20", "B21", "B22", "B23", "B24"]),
        c3.isin(["O10", "O24", "O25"]), c3.isin(["O99", "O94"]), c3.eq("O95")],
        ["Aborto", "Hipertensão (pré-eclâmpsia/eclâmpsia)", "Hemorragia", "Infecção puerperal", "Tromboembolismo", "Outras causas diretas",
         "Cardiopatias (O99.4)", "Doenças respiratórias (O99.5)", "Doenças infecciosas e parasitárias", "Hipertensão/diabetes pré-existentes",
         "Outras afecções maternas (O99)", "Não especificada"], default=None)

def grupo_causa_perinatal(cb):
    c3 = cb.str[:3]
    return np.select([
        c3.isin(["P00", "P01", "P02", "P03", "P04"]),
        c3.isin(["P05", "P07", "P08"]),
        c3.isin(["P10", "P11", "P12", "P13", "P14", "P15", "P20", "P21", "P24", "P28"]),
        c3.isin(["P35", "P36", "P37", "P38", "P39", "A50"]),
        cb.str[:1].eq("Q"),
        (c3 >= "P50") & (c3 <= "P61"),
        ((c3 >= "R00") & (c3 <= "R99")) | c3.eq("P95")],
        ["Feto/RN afetado por fatores maternos, placenta, cordão e membranas",
         "Transtornos ligados à gestação e crescimento fetal",
         "Hipóxia/asfixia e transtornos respiratórios",
         "Infecções específicas do período perinatal",
         "Anomalias congênitas",
         "Transtornos hemorrágicos e hematológicos do feto/RN",
         "Causas mal definidas"], default="Demais causas")

G_IMU = "Reduzíveis por imunoprevenção"; G_GES = "Reduzíveis por atenção à mulher na gestação"
G_PAR = "Reduzíveis por atenção à mulher no parto"; G_RN = "Reduzíveis por atenção ao recém-nascido"
G_DIA = "Reduzíveis por diagnóstico e tratamento adequados"; G_PRO = "Reduzíveis por promoção à saúde"
G_MAL = "Causas mal definidas"; G_ANO = "Anomalias congênitas"; G_DEM = "Demais causas (não claramente evitáveis)"
LBE = [
 ("A17","A17",G_IMU),("A19","A19",G_IMU),("A33","A33",G_IMU),("A35","A37",G_IMU),("A80","A80",G_IMU),("B05","B06",G_IMU),
 ("B16","B16",G_IMU),("B26","B26",G_IMU),("G000","G000",G_IMU),("P350","P350",G_IMU),("P353","P353",G_IMU),
 ("A50","A50",G_GES),("B20","B24",G_GES),("P022","P023",G_GES),("P027","P029",G_GES),("P00","P01",G_GES),("P04","P05",G_GES),
 ("P07","P07",G_GES),("P220","P220",G_GES),("P26","P26",G_GES),("P52","P52",G_GES),("P550","P551",G_GES),("P558","P559",G_GES),
 ("P56","P57",G_GES),("P77","P77",G_GES),
 ("P020","P021",G_PAR),("P024","P026",G_PAR),("P03","P03",G_PAR),("P08","P08",G_PAR),("P10","P15",G_PAR),("P20","P21",G_PAR),
 ("P240","P242",G_PAR),("P248","P249",G_PAR),
 ("P221","P221",G_RN),("P228","P229",G_RN),("P23","P23",G_RN),("P25","P25",G_RN),("P27","P28",G_RN),("P351","P352",G_RN),
 ("P354","P359",G_RN),("P36","P39",G_RN),("P50","P51",G_RN),("P53","P54",G_RN),("P58","P59",G_RN),("P70","P74",G_RN),
 ("P60","P61",G_RN),("P75","P76",G_RN),("P78","P78",G_RN),("P80","P83",G_RN),("P90","P94",G_RN),("P960","P968",G_RN),
 ("A15","A16",G_DIA),("A18","A18",G_DIA),("G001","G009",G_DIA),("G03","G03",G_DIA),("J00","J06",G_DIA),("J12","J18",G_DIA),
 ("J20","J22",G_DIA),("J384","J384",G_DIA),("J40","J42",G_DIA),("J45","J47",G_DIA),("J68","J69",G_DIA),("A70","A74",G_DIA),
 ("A30","A32",G_DIA),("A38","A41",G_DIA),("A46","A46",G_DIA),("A49","A49",G_DIA),("E030","E031",G_DIA),("E10","E14",G_DIA),
 ("E700","E700",G_DIA),("E730","E730",G_DIA),("G40","G41",G_DIA),("Q90","Q90",G_DIA),("N390","N390",G_DIA),("I00","I09",G_DIA),
 ("A00","A09",G_PRO),("A20","A28",G_PRO),("A90","A99",G_PRO),("A75","A79",G_PRO),("A82","A82",G_PRO),("B50","B64",G_PRO),
 ("B65","B83",G_PRO),("B99","B99",G_PRO),("D50","D53",G_PRO),("E40","E64",G_PRO),("E86","E86",G_PRO),("V01","V99",G_PRO),
 ("X40","X49",G_PRO),("R95","R95",G_PRO),("W00","W19",G_PRO),("X00","X09",G_PRO),("X30","X39",G_PRO),("W65","W74",G_PRO),
 ("W75","W84",G_PRO),("W85","W99",G_PRO),("X85","Y09",G_PRO),("Y10","Y34",G_PRO),("W20","W49",G_PRO),("Y60","Y69",G_PRO),
 ("Y83","Y84",G_PRO),("Y40","Y59",G_PRO),
 ("R00","R94",G_MAL),("R96","R99",G_MAL),("P95","P95",G_MAL),("P969","P969",G_MAL)]
LBE_ORDEM = [G_IMU, G_GES, G_PAR, G_RN, G_DIA, G_PRO, G_ANO, G_MAL, G_DEM]

def classifica_evitavel(cb):
    c3 = cb.str[:3]; c4 = cb.str[:4]; out = pd.Series([None] * len(cb), index=cb.index, dtype=object)
    for ini, fim, g in [r for r in LBE if len(r[0]) == 4]:
        hit = out.isna() & (cb.str.len() >= 4) & (c4 >= ini) & (c4 <= fim); out[hit] = g
    for ini, fim, g in [r for r in LBE if len(r[0]) == 3]:
        hit = out.isna() & (c3 >= ini) & (c3 <= fim); out[hit] = g
    out[out.isna() & cb.str[:1].eq("Q")] = G_ANO
    return out.fillna(G_DEM)

FAIXAS_PESO = ["Menos de 1000g", "1000g a 1499g", "1500g a 2499g", "2500g a 3999g", "4000g e mais", "Ignorado / sem informação"]
def faixa_peso(s):
    p = int_val(s, 100, 8000)
    return pd.Series(np.select([p <= 999, p <= 1499, p <= 2499, p <= 3999, p >= 4000], FAIXAS_PESO[:5], default=FAIXAS_PESO[5]), index=s.index)

MOM_FET = ["Antes do parto (anteparto)", "Durante o parto (intraparto)", "Após o parto", "Ignorado / sem informação"]
GC_ORDEM = ["Feto/RN afetado por fatores maternos, placenta, cordão e membranas", "Transtornos ligados à gestação e crescimento fetal",
            "Hipóxia/asfixia e transtornos respiratórios", "Infecções específicas do período perinatal",
            "Transtornos hemorrágicos e hematológicos do feto/RN", "Anomalias congênitas", "Causas mal definidas", "Demais causas"]
DIRETAS = ["Hipertensão (pré-eclâmpsia/eclâmpsia)", "Outras causas diretas", "Hemorragia", "Infecção puerperal", "Aborto", "Tromboembolismo"]
INDIRETAS = ["Doenças infecciosas e parasitárias", "Outras afecções maternas (O99)", "Cardiopatias (O99.4)", "Doenças respiratórias (O99.5)", "Hipertensão/diabetes pré-existentes"]


def prepara(do, fet, ano, meses=None):
    """Aplica as regras aos registros de um ano (meses: conjunto de meses pela data do óbito, ou None).
    Devolve (maternos, fetais, neonatais), cada um com a coluna cnes e as classificações. Mesmos passos do original,
    sem o filtro das unidades-alvo e sem o alias do HCFAMEMA (que só vale para as unidades acompanhadas)."""
    def mes_ok(s):
        if meses is None: return pd.Series(True, index=s.index)
        d = s.astype(str).str.zfill(8)
        return pd.to_numeric(d.str[2:4], errors="coerce").isin(meses)
    do = do.replace({"None": None, "nan": None})
    do["cnes"] = do.CODESTAB.fillna("").astype(str).str.strip().str.zfill(7)
    do["ano"] = pd.to_numeric(do.DTOBITO.astype(str).str[-4:], errors="coerce")
    do = do[do.ano.eq(ano) & mes_ok(do.DTOBITO)].copy()
    do["cb"] = norm_cid(do.CAUSABAS)
    d_ob = pd.to_datetime(do.DTOBITO.astype(str).str.zfill(8), format="%d%m%Y", errors="coerce")
    d_na = pd.to_datetime(do.DTNASC.astype(str).str.zfill(8), format="%d%m%Y", errors="coerce")
    do["idade_dias"] = (d_ob - d_na).dt.days
    u = do.IDADE.fillna("").astype(str).str.strip().str.zfill(3); q = pd.to_numeric(u.str[1:3], errors="coerce")
    fallback = pd.Series(np.select([u.str[0].isin(["0", "1"]), u.str[0].eq("2")], [0, q], default=np.nan), index=do.index)
    do["idade_dias"] = do.idade_dias.fillna(fallback)

    fet = fet.replace({"None": None, "nan": None})
    fet["cnes"] = fet.CODESTAB.fillna("").astype(str).str.strip().str.zfill(7)
    fet["ano"] = pd.to_numeric(fet.DTOBITO.astype(str).str[-4:], errors="coerce")
    fet = fet[fet.ano.eq(ano) & mes_ok(fet.DTOBITO)].copy(); fet["cb"] = norm_cid(fet.CAUSABAS)
    sem = int_val(fet.SEMAGESTAC, 1, 44); peso = int_val(fet.PESO, 100, 8000)
    fet = fet[(sem >= 22).fillna(False) | (peso >= 500).fillna(False)].copy()

    og = do.OBITOGRAV.fillna("").astype(str).str.strip().str[:1].replace("", "9")
    op = do.OBITOPUERP.fillna("").astype(str).str.strip().str[:1].replace({"": "9", "0": "9", "4": "9", "8": "9"})
    c3 = do.cb.str[:3]
    capxv = ((c3 >= "O00") & (c3 <= "O95")) | c3.isin(["O98", "O99"])
    hiv = c3.isin(["B20", "B21", "B22", "B23", "B24"]) | do.cb.isin(["D392", "E230"])
    tet = do.cb.isin(["A34", "M830"]) | c3.eq("F53")
    mulher = do.SEXO.fillna("").astype(str).str.strip().str[:1].isin(["2", "F"])
    mat = do[mulher & (capxv | (hiv & ((og == "1") | (op == "1"))) | (tet & op.isin(["1", "9"])))].copy()
    mat["tipo"] = tipo_materna(mat.cb); mat["grupo"] = grupo_materna(mat.cb)

    neo = do[(do.idade_dias >= 0) & (do.idade_dias <= 27)].copy()
    fet["momento"] = fet.OBITOPARTO.fillna("").astype(str).str.strip().str[:1].map({"1": MOM_FET[0], "2": MOM_FET[1], "3": MOM_FET[2]}).fillna(MOM_FET[3])
    for df in (fet, neo):
        df["faixa_peso"] = faixa_peso(df.PESO); df["grupo_causa"] = grupo_causa_perinatal(df.cb); df["lbe"] = classifica_evitavel(df.cb)
    neo["momento"] = pd.Series(np.select([neo.idade_dias == 0, neo.idade_dias <= 6], ["0 dias", "1-6 dias"], default="7-27 dias"), index=neo.index)
    return mat, fet, neo
