# -*- coding: utf-8 -*-
"""
Genera informe_felicidad.html a partir de plantilla.html y resultados.json.
Uso:  python analisis.py  &&  python generar_informe.py
"""
import json
from datetime import date
from pathlib import Path

BASE = Path(__file__).parent
D = json.loads((BASE / "resultados.json").read_text(encoding="utf-8"))
HTML = (BASE / "plantilla.html").read_text(encoding="utf-8")

MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
         "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
HOY = date.today()
FECHA = f"{HOY.day} de {MESES[HOY.month - 1]} de {HOY.year}"


def f(v, d=2):
    if v is None:
        return "—"
    return f"{v:.{d}f}"


def p(v):
    if v < 0.001:
        return "< 0.001"
    return f"{v:.3f}"


desc = {d["variable"]: d for d in D["descriptivos"]}
score = desc["Felicidad (media 0-6)"]
pct = desc["Felicidad (0-100)"]
prom = desc["Promedio general"]
edad = desc["Edad"]
niv = {n["nivel"]: n for n in D["niveles"]}
grupos = {g["grupo"]: g for g in D["grupos"]}
cg = D["comparacion_genero"]

# ------------------------------------------------------------------ KPI
kpis = [
    ("24", "Estudiantes", "29 ítems · escala 0–6"),
    (f"{f(score['media'])}<small>/6</small>", "Felicidad media", f"{f(pct['media'])}% de la escala"),
    (f"{f(score['sd'])}", "Desviación estándar", f"varianza {f(score['varianza'])}"),
    (f"{f(D['fiabilidad']['alfa'], 3)}", "Alfa de Cronbach", "consistencia interna"),
    (f"{f(D['correlaciones'][0]['r'], 3)}", "r felicidad–promedio", f"p = {p(D['correlaciones'][0]['p'])}"),
]
kpi_html = "\n    ".join(
    f'<div class="kpi"><div class="v">{v}</div><div class="l">{l}</div></div>'
    for v, l, _ in kpis
)

# ------------------------------------------------------------------ descriptivos
filas = [
    ("Felicidad (0–6)", score, 3),
    ("Felicidad (%)", pct, 1),
    ("Promedio general", prom, 2),
    ("Edad (años)", edad, 1),
]
cuerpo = []
for nombre, d, dec in filas:
    cuerpo.append(
        "<tr>"
        f"<td>{nombre}</td><td>{d['n']}</td><td>{f(d['media'], dec)}</td>"
        f"<td>{f(d['mediana'], dec)}</td><td>{f(d['sd'], dec)}</td>"
        f"<td>{f(d['varianza'], dec)}</td><td>{f(d['cv'], 1)}</td>"
        f"<td>{f(d['min'], dec)}</td><td>{f(d['q1'], dec)}</td>"
        f"<td>{f(d['q3'], dec)}</td><td>{f(d['max'], dec)}</td>"
        f"<td>{f(d['asimetria'])}</td><td>{f(d['curtosis'])}</td>"
        f"<td>{p(d['shapiro_p'])}</td>"
        f"<td>[{f(d['ic95'][0], dec)} ; {f(d['ic95'][1], dec)}]</td>"
        "</tr>"
    )
tabla_desc = (
    '<div class="tbl-wrap"><table><thead><tr>'
    "<th>Variable</th><th>n</th><th>Media</th><th>Mediana</th><th>DE</th><th>Varianza</th>"
    "<th>CV %</th><th>Mín</th><th>Q1</th><th>Q3</th><th>Máx</th><th>Asim.</th>"
    "<th>Curt.</th><th>Shapiro p</th><th>IC 95% media</th></tr></thead><tbody>"
    + "".join(cuerpo)
    + "</tbody></table>"
    '<div class="tbl-note">Varianza y DE con divisor n − 1. CV = DE / media × 100. '
    "Shapiro–Wilk: p &gt; 0.05 indica compatibilidad con la normalidad.</div></div>"
)

# ------------------------------------------------------------------ matriz
mv = D["matriz"]["variables"]
cov = D["matriz"]["covarianza"]
cor = D["matriz"]["correlacion"]
pares = [(0, 1, "Felicidad – Promedio"), (0, 2, "Felicidad – Edad"), (1, 2, "Promedio – Edad")]
lectura = [
    "Asociación débil y no significativa",
    "Prácticamente nula",
    "Muy débil y negativa",
]
mfilas = "".join(
    f"<tr><td>{lab}</td><td>{f(cov[i][j], 3)}</td><td>{f(cor[i][j], 3)}</td>"
    f"<td>{f(cor[i][j] ** 2, 3)}</td><td style='text-align:left'>{lectura[k]}</td></tr>"
    for k, (i, j, lab) in enumerate(pares)
)
tabla_matriz = (
    '<div class="tbl-wrap" style="margin-top:18px"><table><thead><tr>'
    "<th>Par de variables</th><th>Covarianza</th><th>r de Pearson</th><th>r²</th>"
    "<th>Lectura</th></tr></thead><tbody>" + mfilas + "</tbody></table>"
    '<div class="tbl-note">Diagonal de la matriz de covarianzas: varianzas '
    f"(felicidad {f(cov[0][0], 2)} · promedio {f(cov[1][1], 2)} · edad {f(cov[2][2], 2)}). "
    "n = 23 por el promedio perdido.</div></div>"
)

# ------------------------------------------------------------------ items
ifl = []
for it in D["items"]:
    bajo = it["r_item_total"] < 0.20
    ancho = max(0.0, min(100.0, it["r_item_total"] / 0.8 * 100))
    barra = (
        f'<span class="rtrack"><span class="rfill{" neg" if it["r_item_total"] < 0 else ""}" '
        f'style="width:{ancho:.0f}%"></span></span>'
        f'<span class="rnum{" flag" if bajo else ""}">{f(it["r_item_total"], 3)}</span>'
    )
    ifl.append(
        "<tr>"
        f"<td>Ítem {it['item']}</td><td>{it['n']}</td><td>{f(it['media'])}</td>"
        f"<td>{f(it['sd'])}</td><td>{f(it['varianza'])}</td>"
        f"<td style='text-align:left'>{barra}</td>"
        f"<td>{f(it['alfa_si_elimina'], 3)}</td>"
        f"<td>{f(it['pct_resp_max'], 1)}</td><td>{f(it['pct_resp_min'], 1)}</td>"
        "</tr>"
    )
tabla_items = "".join(ifl)

# ------------------------------------------------------------------ pruebas
t_g = cg["t"]
trab, beca = D["biseriales"]
pruebas = [
    ("Shapiro–Wilk", "Felicidad", f"W = {f(score['shapiro_W'], 3)}", score["shapiro_p"], "Normal: vía paramétrica"),
    ("Shapiro–Wilk", "Promedio general", f"W = {f(prom['shapiro_W'], 3)}", prom["shapiro_p"], "No normal: se usa Spearman"),
    ("Shapiro–Wilk", "Edad", f"W = {f(edad['shapiro_W'], 3)}", edad["shapiro_p"], "No normal: se usa Spearman"),
    ("Levene", "Género", f"W = {f(cg['levene_W'], 3)}", cg["levene_p"], "Varianzas homogéneas"),
    ("t de Welch", "Género", f"t({f(cg['gl_welch'], 1)}) = {f(t_g, 3)}", cg["p_t"], "Sin diferencia significativa"),
    ("U de Mann–Whitney", "Género", f"U = {f(cg['U'], 1)}", cg["p_u"], "Confirma el resultado"),
    ("t de Welch", "Trabaja", f"t = {f(trab['t'], 3)}", trab["p"], "Sin diferencia significativa"),
    ("t de Welch", "Beca", f"t = {f(beca['t'], 3)}", beca["p"], "Sin diferencia significativa"),
]
pruebas += [
    ("Pearson", "Felicidad – Promedio", f"r = {f(D['correlaciones'][0]['r'], 3)}", D["correlaciones"][0]["p"], "Asociación no significativa"),
    ("Spearman", "Felicidad – Promedio", f"ρ = {f(D['correlaciones'][0]['rho'], 3)}", D["correlaciones"][0]["p_rho"], "Confirma asociación débil"),
    ("Pearson", "Felicidad – Edad", f"r = {f(D['correlaciones'][1]['r'], 3)}", D["correlaciones"][1]["p"], "Sin asociación"),
]
tabla_pruebas = (
    '<div class="tbl-wrap"><table><thead><tr><th>Prueba</th><th>Par / grupo</th>'
    "<th>Estadístico</th><th>p</th><th>Decisión</th></tr></thead><tbody>"
    + "".join(
        f"<tr><td>{a}</td><td style='text-align:left'>{b}</td><td>{c}</td>"
        f"<td>{p(pv)}</td><td style='text-align:left'>{dec}</td></tr>"
        for a, b, c, pv, dec in pruebas
    )
    + "</tbody></table><div class='tbl-note'>α = 0.05. Los p se reportan a tres decimales; "
    "p &lt; 0.001 se indica como tal.</div></div>"
)

# ------------------------------------------------------------------ regresiones
rfl = []
for clave, nombre in [("promedio", "Promedio general"), ("edad", "Edad")]:
    r = D["regresiones"][clave]
    rfl.append(
        "<tr>"
        f"<td>Felicidad ~ {nombre}</td><td>{f(r['pendiente'], 4)}</td>"
        f"<td>[{f(r['ic95_pendiente'][0], 3)} ; {f(r['ic95_pendiente'][1], 3)}]</td>"
        f"<td>{f(r['intercepto'], 3)}</td><td>{f(r['r2'], 3)}</td>"
        f"<td>{p(r['p'])}</td><td>{r['n']}</td><td>{f(r['se_estimacion'], 3)}</td>"
        "</tr>"
    )
tabla_reg = (
    '<div class="tbl-wrap"><table><thead><tr><th>Modelo</th><th>b (pendiente)</th>'
    "<th>IC 95% de b</th><th>a (intercepto)</th><th>R²</th><th>p</th><th>n</th>"
    "<th>Error típico</th></tr></thead><tbody>" + "".join(rfl) + "</tbody></table>"
    '<div class="tbl-note">Mínimos cuadrados ordinarios. La pendiente expresa el cambio en '
    "felicidad (escala 0–6) por cada unidad de la variable predictora.</div></div>"
)

# ------------------------------------------------------------------ grupos
def sd_de(campo, valor):
    vals = [r["score"] for r in D["registros"] if r[campo] == valor]
    m = sum(vals) / len(vals)
    return (sum((v - m) ** 2 for v in vals) / (len(vals) - 1)) ** 0.5


def fila_grupo(comp, grupo, n, media, sd, dif, est, pv, d):
    return (f"<tr><td>{comp}</td><td style='text-align:left'>{grupo}</td><td>{n}</td>"
            f"<td>{f(media)}</td><td>{f(sd)}</td><td>{dif}</td><td>{est}</td>"
            f"<td>{pv}</td><td>{d}</td></tr>")

gf, gm = grupos["Femenino"], grupos["Masculino"]
filas_g = [
    fila_grupo("Género", "Femenino", gf["n"], gf["media"], gf["sd"],
               f(cg["diferencia"]), f"t = {f(t_g, 3)}", p(cg["p_t"]), f(cg["d"])),
    fila_grupo("Género", "Masculino", gm["n"], gm["media"], gm["sd"],
               "—", f"U = {f(cg['U'], 1)}", p(cg["p_u"]), "—"),
    fila_grupo("Trabaja", "Sí", trab["n_si"], trab["media_si"], sd_de("trabaja", "Si"),
               f(trab["media_si"] - trab["media_no"]), f"t = {f(trab['t'], 3)}", p(trab["p"]), "—"),
    fila_grupo("Trabaja", "No", trab["n_no"], trab["media_no"], sd_de("trabaja", "No"),
               "—", "—", "—", "—"),
    fila_grupo("Beca", "Sí", beca["n_si"], beca["media_si"], sd_de("beca", "Si"),
               f(beca["media_si"] - beca["media_no"]), f"t = {f(beca['t'], 3)}", p(beca["p"]), "—"),
    fila_grupo("Beca", "No", beca["n_no"], beca["media_no"], sd_de("beca", "No"),
               "—", "—", "—", "—"),
]
tabla_grupos = (
    '<div class="tbl-wrap" style="margin-top:18px"><table><thead><tr>'
    "<th>Comparación</th><th>Grupo</th><th>n</th><th>Media</th><th>DE</th>"
    "<th>Diferencia</th><th>Estadístico</th><th>p</th><th>d de Cohen</th></tr></thead><tbody>"
    + "".join(filas_g)
    + "</tbody></table><div class='tbl-note'>DE calculada sobre los casos de cada subgrupo; "
    "la comparación se basa en la t de Welch. d de Cohen solo se reporta para género.</div></div>"
)

# ------------------------------------------------------------------ casos
def gp(v):
    """Promedio sin decimales innecesarios."""
    if v is None:
        return "—"
    return f"{v:g}"


cfl = []
for i, r in enumerate(D["registros"], 1):
    nivel = r["nivel"]
    cfl.append(
        "<tr>"
        f"<td>{i}</td><td>{r['num_control']}</td><td style='text-align:left'>{r['nombre']}</td>"
        f"<td>{r['genero'] or '—'}</td><td>{int(r['edad']) if r['edad'] else '—'}</td>"
        f"<td>{r['trabaja'] or '—'}</td><td>{r['beca'] or '—'}</td>"
        f"<td>{gp(r['promedio'])}</td>"
        f"<td>{f(r['suma'], 1)}</td><td>{f(r['score'], 3)}</td><td>{f(r['pct'], 1)}</td>"
        f"<td><span class='badge b-{nivel.lower()}'>{nivel}</span></td>"
        "</tr>"
    )
tabla_casos = "".join(cfl)

# ------------------------------------------------------------------ extremos
def tabla_extremos(rows):
    return "".join(
        f"<tr><td>{r['num_control']}</td><td>{f(r['score'], 3)}</td>"
        f"<td>{gp(r['promedio'])}</td>"
        f"<td>{int(r['edad']) if r['edad'] else '—'}</td></tr>"
        for r in rows
    )

top3 = tabla_extremos(D["extremos"]["top"])
bot3 = tabla_extremos(list(reversed(D["extremos"]["bottom"])))

# ------------------------------------------------------------------ sutituciones
alfas = [it["alfa_si_elimina"] for it in D["items"]]
rep = {
    "__XLSX__": D["meta"]["archivo"],
    "__FECHA__": FECHA,
    "__KPI__": kpi_html,
    "__TERCILES__": (f"bajo &lt; {f(D['cortes']['bajo_hasta'])}, "
                     f"medio {f(D['cortes']['bajo_hasta'])}–{f(D['cortes']['medio_hasta'])}, "
                     f"alto ≥ {f(D['cortes']['medio_hasta'])}"),
    "__TABLA_DESC__": tabla_desc,
    "__TABLA_MATRIZ__": tabla_matriz,
    "__TABLA_ITEMS__": tabla_items,
    "__TABLA_PRUEBAS__": tabla_pruebas,
    "__TABLA_REG__": tabla_reg,
    "__TABLA_GRUPOS__": tabla_grupos,
    "__TABLA_CASOS__": tabla_casos,
    "__TOP3__": top3,
    "__BOT3__": bot3,
    "__COVFP__": f(cov[0][1], 3),
    "__RFP__": f(D["correlaciones"][0]["r"], 3),
    "__PFP__": p(D["correlaciones"][0]["p"]),
    "__ALFA__": f(D["fiabilidad"]["alfa"], 3),
    "__ALFA_RANGO__": f"{f(min(alfas), 3)} – {f(max(alfas), 3)}",
    "__M_SCORE__": f(score["media"]),
    "__M_PCT__": f(pct["media"], 1),
    "__MED_SCORE__": f(score["mediana"]),
    "__Q1__": f(score["q1"]),
    "__Q3__": f(score["q3"]),
    "__SD__": f(score["sd"]),
    "__VAR__": f(score["varianza"], 3),
    "__IC__": f"[{f(score['ic95'][0])} ; {f(score['ic95'][1])}]",
    "__CV__": f(score["cv"], 1),
    "__ASIM__": f(score["asimetria"]),
    "__CURT__": f(score["curtosis"]),
    "__SW__": p(score["shapiro_p"]),
    "__C1__": f(D["cortes"]["bajo_hasta"]),
    "__C2__": f(D["cortes"]["medio_hasta"]),
    "__N_ALTO__": str(niv["Alto"]["n"]),
    "__N_MEDIO__": str(niv["Medio"]["n"]),
    "__N_BAJO__": str(niv["Bajo"]["n"]),
    "__MIN__": f(score["min"]),
    "__MAX__": f(score["max"]),
    "__ITMAX__": f(D["items"][0]["media"]),
    "__ITMIN__": f(D["items"][-1]["media"]),
    "__M_M__": f(gm["media"]),
    "__SD_M__": f(gm["sd"]),
    "__M_F__": f(gf["media"]),
    "__SD_F__": f(gf["sd"]),
    "__DIF_G__": f(abs(cg["diferencia"])),
    "__GL__": f(cg["gl_welch"], 1),
    "__T_G__": f(t_g, 3),
    "__P_G__": p(cg["p_t"]),
    "__JSON__": json.dumps(D, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"),
}

salida = HTML
for k, v in rep.items():
    if k not in salida:
        print("AVISO: token no encontrado en la plantilla:", k)
    salida = salida.replace(k, str(v))

# tokens restantes sin resolver
import re
resto = sorted(set(re.findall(r"__[A-Z0-9_]+__", salida)))
if resto:
    print("Tokens sin resolver:", resto)

destino = BASE / "informe_felicidad.html"
destino.write_text(salida, encoding="utf-8")
print("OK ->", destino.name, f"({len(salida)/1024:.0f} KB)")
