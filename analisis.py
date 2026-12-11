# -*- coding: utf-8 -*-
"""
Analisis estadistico del test de felicidad (29 items, escala 0-6).
Fuente: 2026_ITESS_TICS_TI701-TINV1_resultados de ite.xlsx

Genera:
  - resultados.json  (todos los calculos que consume el HTML)
  - imprime un resumen en consola para redactar el informe
"""
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

BASE = Path(__file__).parent
XLSX = BASE / "2026_ITESS_TICS_TI701-TINV1_resultados de ite.xlsx"
OUT_JSON = BASE / "resultados.json"

N_ITEMS = 29
ESCALA_MAX = 6

# ---------------------------------------------------------------- lectura
raw = pd.read_excel(XLSX, header=0, engine="openpyxl")
raw = raw.dropna(how="all")

item_cols = [f"item{i}" for i in range(1, N_ITEMS + 1)]
df = pd.DataFrame({
    "num_control": raw["Numero de control"].astype(str).str.strip(),
    "nombre": raw["Apellidos-Nombre"].astype(str).str.strip(),
    "genero_raw": raw["Genero"].astype(str).str.strip(),
    "edad": pd.to_numeric(raw["Edad"], errors="coerce"),
    "trabaja_raw": raw["Trabaja (SI/No)"].astype(str).str.strip(),
    "beca_raw": raw["Beca (SI/No)"].astype(str).str.strip(),
    "promedio_raw": raw["Promedio general"],
})
for c in item_cols:
    df[c] = pd.to_numeric(raw[c], errors="coerce")

# ---------------------------------------------------------------- limpieza
genero_map = {
    "masculino": "Masculino", "masculine": "Masculino", "maculino": "Masculino",
    "femenino": "Femenino", "feminono": "Femenino", "femenina": "Femenino",
}
df["genero"] = df["genero_raw"].str.lower().map(genero_map)

def si_no(v):
    v = str(v).strip().lower()
    if v in ("si", "sí", "s"):
        return "Si"
    if v in ("no", "n"):
        return "No"
    return np.nan

df["trabaja"] = df["trabaja_raw"].map(si_no)
df["beca"] = df["beca_raw"].map(si_no)

# Promedio: los valores < 50 estan en otra escala (4.07 sobre 10) -> se anulan
df["promedio"] = pd.to_numeric(df["promedio_raw"], errors="coerce")
df.loc[df["promedio"] < 50, "promedio"] = np.nan

# Items fuera de rango -> nulos
items = df[item_cols].copy()
items = items.where((items >= 0) & (items <= ESCALA_MAX))

df["items_validos"] = items.notna().sum(axis=1)
df["suma"] = items.sum(axis=1, skipna=True)
df["score"] = items.mean(axis=1, skipna=True)          # media 0-6
df["pct"] = df["score"] / ESCALA_MAX * 100             # 0-100

registros = df[["num_control", "nombre", "genero", "edad", "trabaja", "beca",
                "promedio", "suma", "score", "pct", "items_validos"]].copy()
registros["nivel"] = ""

# ---------------------------------------------------------------- descriptivos
def describir(x, nombre):
    x = pd.Series(x).dropna().astype(float)
    n = len(x)
    m = x.mean()
    sd = x.std(ddof=1)
    se = sd / math.sqrt(n)
    tcrit = stats.t.ppf(0.975, n - 1)
    return {
        "variable": nombre,
        "n": int(n),
        "media": m,
        "mediana": float(x.median()),
        "sd": sd,
        "varianza": float(x.var(ddof=1)),
        "min": float(x.min()),
        "q1": float(x.quantile(0.25)),
        "q3": float(x.quantile(0.75)),
        "max": float(x.max()),
        "rango": float(x.max() - x.min()),
        "cv": sd / m * 100,
        "se": se,
        "ic95": [m - tcrit * se, m + tcrit * se],
        "asimetria": float(stats.skew(x, bias=False)),
        "curtosis": float(stats.kurtosis(x, bias=False)),
        "shapiro_W": float(stats.shapiro(x).statistic),
        "shapiro_p": float(stats.shapiro(x).pvalue),
    }

desc_score = describir(df["score"], "Felicidad (media 0-6)")
desc_pct = describir(df["pct"], "Felicidad (0-100)")
desc_prom = describir(df["promedio"], "Promedio general")
desc_edad = describir(df["edad"], "Edad")

# ---------------------------------------------------------------- items
item_stats = []
for i, c in enumerate(item_cols, start=1):
    x = items[c].dropna()
    resto = items.drop(columns=[c]).mean(axis=1)
    ok = items[c].notna() & resto.notna()
    r_it = stats.pearsonr(items.loc[ok, c], resto[ok])
    item_stats.append({
        "item": i,
        "n": int(x.size),
        "media": float(x.mean()),
        "sd": float(x.std(ddof=1)),
        "varianza": float(x.var(ddof=1)),
        "min": float(x.min()),
        "max": float(x.max()),
        "r_item_total": float(r_it[0]),
        "p_r": float(r_it[1]),
        "pct_resp_max": float((x == ESCALA_MAX).mean() * 100),
        "pct_resp_min": float((x == 0).mean() * 100),
    })
item_stats = sorted(item_stats, key=lambda d: d["media"], reverse=True)
for pos, d in enumerate(item_stats, start=1):
    d["rank"] = pos

# ---------------------------------------------------------------- fiabilidad
# Una sola respuesta faltante (item10 en un caso): se imputa con la media de
# los items respondidos de esa persona, unicamente para el analisis de fiabilidad.
items_rel = items.apply(lambda r: r.fillna(r.mean()), axis=1)
k = N_ITEMS
var_items = items_rel.var(axis=0, ddof=1)
sum_var = var_items.sum()
var_total = items_rel.sum(axis=1).var(ddof=1)
alpha = k / (k - 1) * (1 - sum_var / var_total)

alpha_del = []
for c in item_cols:
    sub = items_rel.drop(columns=[c])
    v = sub.var(axis=0, ddof=1).sum()
    vt = sub.sum(axis=1).var(ddof=1)
    alpha_del.append(float(k - 1) / (k - 2) * (1 - v / vt))

for i, d in enumerate(sorted(item_stats, key=lambda z: z["item"])):
    d["alfa_si_elimina"] = alpha_del[i]

# ---------------------------------------------------------------- correlaciones
def par(x, y, nombre):
    d = pd.DataFrame({"x": x, "y": y}).dropna()
    r, p = stats.pearsonr(d["x"], d["y"])
    rho, ps = stats.spearmanr(d["x"], d["y"])
    return {"par": nombre, "n": int(len(d)), "r": float(r), "p": float(p),
            "rho": float(rho), "p_rho": float(ps)}

pares = [
    par(df["score"], df["promedio"], "Felicidad vs Promedio"),
    par(df["score"], df["edad"], "Felicidad vs Edad"),
    par(df["promedio"], df["edad"], "Promedio vs Edad"),
]

def punto_biserial(binvar, y, nombre):
    d = pd.DataFrame({"b": binvar, "y": y}).dropna()
    g1 = d.loc[d.b == "Si", "y"]
    g0 = d.loc[d.b == "No", "y"]
    t, p = stats.ttest_ind(g1, g0, equal_var=False)
    return {"par": nombre, "n": int(len(d)), "n_si": int(len(g1)), "n_no": int(len(g0)),
            "media_si": float(g1.mean()), "media_no": float(g0.mean()),
            "t": float(t), "p": float(p)}

biseriales = [
    punto_biserial(df["trabaja"], df["score"], "Felicidad: trabaja vs no trabaja"),
    punto_biserial(df["beca"], df["score"], "Felicidad: beca vs sin beca"),
]

# Matriz de covarianza / correlacion entre variables numericas
vars_num = pd.DataFrame({
    "Felicidad": df["score"],
    "Promedio": df["promedio"],
    "Edad": df["edad"],
})
cov = vars_num.cov().values
cor = vars_num.corr().values
mat_n = vars_num.dropna().shape[0]

# Matriz items (para el mapa de calor secundario, primeras 29)
cov_items = items.cov().values
cor_items = items.corr().values

# ---------------------------------------------------------------- regresiones
def regresion(x, y):
    d = pd.DataFrame({"x": x, "y": y}).dropna()
    res = stats.linregress(d["x"], d["y"])
    n = len(d)
    tcrit = stats.t.ppf(0.975, n - 2)
    return {
        "n": int(n),
        "pendiente": float(res.slope),
        "intercepto": float(res.intercept),
        "r": float(res.rvalue),
        "r2": float(res.rvalue ** 2),
        "p": float(res.pvalue),
        "se_pendiente": float(res.stderr),
        "ic95_pendiente": [float(res.slope - tcrit * res.stderr),
                           float(res.slope + tcrit * res.stderr)],
        "se_estimacion": float(np.sqrt(np.sum((d.y - (res.intercept + res.slope * d.x)) ** 2) / (n - 2))),
        "puntos": [{"x": float(a), "y": float(b)} for a, b in zip(d.x, d.y)],
    }

reg_prom = regresion(df["promedio"], df["score"])
reg_edad = regresion(df["edad"], df["score"])

# ---------------------------------------------------------------- grupos
grupos = []
for g in ["Femenino", "Masculino"]:
    x = df.loc[df["genero"] == g, "score"].dropna()
    grupos.append({"grupo": g, "n": int(len(x)), "media": float(x.mean()),
                   "sd": float(x.std(ddof=1)), "mediana": float(x.median()),
                   "min": float(x.min()), "max": float(x.max()),
                   "q1": float(x.quantile(0.25)), "q3": float(x.quantile(0.75))})

f = df.loc[df["genero"] == "Femenino", "score"].dropna()
m = df.loc[df["genero"] == "Masculino", "score"].dropna()
t_g, p_g = stats.ttest_ind(f, m, equal_var=False)
u_g, pu_g = stats.mannwhitneyu(f, m, alternative="two-sided")
sp = math.sqrt(((len(f) - 1) * f.var(ddof=1) + (len(m) - 1) * m.var(ddof=1)) / (len(f) + len(m) - 2))
d_cohen = (f.mean() - m.mean()) / sp
levene = stats.levene(f, m)
comp_genero = {"n_f": int(len(f)), "n_m": int(len(m)), "t": float(t_g), "gl_welch": float(
    (f.var(ddof=1) / len(f) + m.var(ddof=1) / len(m)) ** 2 /
    ((f.var(ddof=1) / len(f)) ** 2 / (len(f) - 1) + (m.var(ddof=1) / len(m)) ** 2 / (len(m) - 1))),
    "p_t": float(p_g), "U": float(u_g), "p_u": float(pu_g), "d": float(d_cohen),
    "levene_W": float(levene.statistic), "levene_p": float(levene.pvalue),
    "diferencia": float(f.mean() - m.mean())}

# ---------------------------------------------------------------- niveles
q1s, q2s = df["score"].quantile([1 / 3, 2 / 3])
df["nivel"] = np.where(df["score"] < q1s, "Bajo",
                       np.where(df["score"] < q2s, "Medio", "Alto"))
registros["nivel"] = df["nivel"]
niveles = df["nivel"].value_counts().reindex(["Bajo", "Medio", "Alto"]).fillna(0)
niveles_tab = [{"nivel": k_, "n": int(v), "pct": float(v / len(df) * 100)}
               for k_, v in niveles.items()]
cortes = {"bajo_hasta": float(q1s), "medio_hasta": float(q2s)}

# ---------------------------------------------------------------- histograma
hist_pct, edges = np.histogram(df["pct"].dropna(), bins=8)
histograma = [{"desde": float(edges[i]), "hasta": float(edges[i + 1]),
               "n": int(hist_pct[i])} for i in range(len(hist_pct))]

# ---------------------------------------------------------------- casos extremos
reg_sorted = registros.sort_values("score", ascending=False)
top3 = reg_sorted.head(3).to_dict("records")
bot3 = reg_sorted.tail(3).to_dict("records")
# NaN -> null para que el JSON sea válido en el navegador
reg_json = json.loads(reg_sorted.to_json(orient="records"))
top3 = json.loads(reg_sorted.head(3).to_json(orient="records"))
bot3 = json.loads(reg_sorted.tail(3).to_json(orient="records"))

# ---------------------------------------------------------------- salida
salida = {
    "meta": {
        "archivo": XLSX.name,
        "n": int(len(df)),
        "n_items": N_ITEMS,
        "escala_max": ESCALA_MAX,
        "suma_max": N_ITEMS * ESCALA_MAX,
        "n_promedio_valido": int(df["promedio"].notna().sum()),
        "n_promedio_perdido": int(df["promedio"].isna().sum()),
        "items_sin_respuesta": int(items.isna().sum().sum()),
        "matriz_n": int(mat_n),
    },
    "descriptivos": [desc_score, desc_pct, desc_prom, desc_edad],
    "items": item_stats,
    "fiabilidad": {"alfa": float(alpha), "k": k,
                   "alfa_si_elimina": alpha_del,
                   "alfa_min": float(min(alpha_del)),
                   "alfa_max": float(max(alpha_del))},
    "correlaciones": pares,
    "biseriales": biseriales,
    "matriz": {"variables": ["Felicidad", "Promedio", "Edad"],
               "covarianza": cov.tolist(), "correlacion": cor.tolist()},
    "matriz_items": {"covarianza": cov_items.tolist(), "correlacion": cor_items.tolist()},
    "regresiones": {"promedio": reg_prom, "edad": reg_edad},
    "grupos": grupos,
    "comparacion_genero": comp_genero,
    "niveles": niveles_tab,
    "cortes": cortes,
    "histograma": histograma,
    "registros": reg_json,
    "extremos": {"top": top3, "bottom": bot3},
}

OUT_JSON.write_text(json.dumps(salida, ensure_ascii=False, indent=1, allow_nan=False), encoding="utf-8")

# ---------------------------------------------------------------- resumen
print("N =", len(df), "| items =", N_ITEMS)
for d in salida["descriptivos"]:
    print(f"{d['variable']:<26} n={d['n']:>2} M={d['media']:.3f} SD={d['sd']:.3f} "
          f"Var={d['varianza']:.3f} CV={d['cv']:.1f}% [{d['min']:.2f}-{d['max']:.2f}] "
          f"As={d['asimetria']:.2f} Cu={d['curtosis']:.2f} SWp={d['shapiro_p']:.4f}")
print("alfa =", round(alpha, 4))
for p_ in salida["correlaciones"] + salida["biseriales"]:
    print(p_)
print("cov\n", np.round(cov, 3))
print("cor\n", np.round(cor, 3))
print("reg promedio r2=", round(reg_prom["r2"], 4), "p=", round(reg_prom["p"], 4))
print("reg edad r2=", round(reg_edad["r2"], 4), "p=", round(reg_edad["p"], 4))
print("genero", comp_genero)
print("niveles", niveles_tab, cortes)
print("items top/bottom:", item_stats[0]["item"], item_stats[0]["media"],
      item_stats[-1]["item"], item_stats[-1]["media"])
print("promedio casos:", salida["meta"]["n_promedio_valido"], "perdidos:", salida["meta"]["n_promedio_perdido"])
