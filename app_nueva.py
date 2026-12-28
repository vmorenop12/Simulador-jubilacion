"""Pantalla del simulador. Los cálculos están en modelo.py."""
import numpy as np
import plotly.graph_objects as go
import streamlit as st

import modelo as m

VERDE, NARANJA, GRIS = "#0f766e", "#d97706", "#8a9a97"
SIN_BOTONES = {"displayModeBar": False}

# Información de cada producto. Contrastar con CNMV, DGSFP y Agencia Tributaria.
FICHAS = {
    "Fondo indexado": dict(
        que="Copia un índice, como el MSCI World, que reúne empresas de muchos países. "
            "Nadie elige las inversiones una a una, y por eso suele ser barato.",
        bien=["Comisiones bajas", "Puedes vender cuando quieras",
              "Puedes cambiar de fondo sin pagar impuestos en ese momento"],
        mal=["Si el mercado cae, tu dinero también", "No desgravas al aportar"],
        impuestos="Pagas solo por lo que ganes, y al vender."),
    "Plan de pensiones indexado": dict(
        que="Un plan de pensiones que invierte copiando índices. Junta las reglas "
            "fiscales de un plan con un coste más bajo que el de los planes tradicionales.",
        bien=["Desgravas lo que aportas cada año", "Más barato que un plan tradicional"],
        mal=["Límite de 1.500 € al año", "No puedes sacar el dinero cuando quieras"],
        impuestos="Ahorras al aportar. Al cobrarlo tributa todo, como si fuera un sueldo."),
    "Fondo de gestión activa": dict(
        que="Un equipo de gestores elige dónde invertir e intenta ganar más que el mercado.",
        bien=["Puedes vender cuando quieras",
              "Puedes cambiar de fondo sin pagar impuestos en ese momento"],
        mal=["Comisiones más altas", "Pagar más no garantiza ganar más",
             "Si el mercado cae, tu dinero también"],
        impuestos="Pagas solo por lo que ganes, y al vender."),
    "Plan de pensiones de gestión activa": dict(
        que="El plan de pensiones tradicional, como muchos de los que ofrecen los bancos. "
            "Un gestor decide las inversiones.",
        bien=["Desgravas lo que aportas cada año", "Te ayuda a no tocar el dinero"],
        mal=["Comisiones más altas", "Límite de 1.500 € al año",
             "No puedes sacar el dinero cuando quieras"],
        impuestos="Ahorras al aportar. Al cobrarlo tributa todo, como si fuera un sueldo."),
}
ESCENARIOS = {"Siguen igual": 0.0, "Bajan un 10 %": 0.10, "Bajan un 21 %": 0.21}

st.set_page_config(page_title="Simulador de jubilación", page_icon="🌱", layout="wide")
st.html("""<style>
.block-container{max-width:1120px;padding-top:4.8rem;padding-bottom:6rem}
.tarjeta{background:#f1f6f5;color:#17302d;border-radius:16px;padding:1.1rem 1.25rem;margin:0 0 .9rem}
.tarjeta p{margin:.25rem 0}
.portada{background:#0f766e;color:#fff;border-radius:18px;padding:1.4rem 1.5rem}
.portada h1{color:#fff;font-size:clamp(1.45rem,4.6vw,2.2rem);line-height:1.2;margin:0;padding:0}
.portada p{margin:.5rem 0 0;color:#e3f3f1}
.grande{font-size:clamp(1.9rem,7vw,2.6rem);font-weight:700;line-height:1.1}
.nota{color:#526460;font-size:.88rem}
.bien{background:#e2f3ec}.medio{background:#fdf1dc}.mal{background:#fce8e4}
.titulo{font-weight:700;font-size:1.12rem}
.barra{display:flex;height:42px;border-radius:10px;overflow:hidden;margin:.6rem 0 .5rem;background:#dfe9e7}
.barra div{display:flex;align-items:center;justify-content:center;font-weight:700;white-space:nowrap;overflow:hidden}
.leyenda{display:flex;flex-wrap:wrap;gap:.2rem 1.2rem;font-size:.92rem}
.punto{display:inline-block;width:11px;height:11px;border-radius:3px;margin-right:.35rem}
.rejilla{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,300px),1fr));gap:.9rem}
.rejilla3{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,145px),1fr));gap:.9rem}
.rejilla .tarjeta,.rejilla3 .tarjeta{margin:0}
.elegido{outline:3px solid #0f766e}
.etiqueta{background:#0f766e;color:#fff;border-radius:20px;padding:.1rem .6rem;font-size:.75rem;font-weight:600;line-height:1.6;height:fit-content}
.resumen{display:none}
@media(max-width:640px){.resumen{display:block;position:fixed;left:0;right:0;bottom:0;z-index:999;background:#17302d;color:#fff;padding:.7rem 6.5rem .8rem 1rem;font-size:.95rem;line-height:1.35}}
.pista{position:relative;height:14px;border-radius:7px;background:#dfe9e7;margin:.35rem 0}
.pista div{position:absolute;top:0;height:14px;border-radius:7px;background:#0f766e}
.fila{display:flex;justify-content:space-between;gap:.8rem;flex-wrap:wrap}
</style>""")


def eur(x):
    return f"{x:,.0f} €".replace(",", ".")


def num(x):
    return f"{x:.2f}".rstrip("0").rstrip(".").replace(".", ",")


def de_cada_100(p):
    if 0 < p < 0.01:
        return "menos de 1"
    if 0.99 < p < 1:
        return "más de 99"
    return f"{100 * p:.0f}"


@st.cache_data(max_entries=200)
def simular(edad, rentabilidad, volatilidad, comision):
    return m.simular(edad, rentabilidad, volatilidad, comision, n=3000)


st.html("""<div class="portada"><h1>¿Cuánto tendrías que ahorrar para tu jubilación?</h1>
<p>Responde a unas preguntas y mira al momento qué parte cubre la pensión pública
y cuánto tendrías que poner tú.</p></div>""")

izquierda, derecha = st.columns([5, 7], gap="large")

# ---------------------------------------------------------------- Preguntas
with izquierda:
    st.subheader("Tu situación")
    edad = st.slider("¿Cuántos años tienes?", 18, 62, 35)
    salario = st.number_input("¿Cuánto ganas al año? (bruto, en €)",
                              12000, 150000, 22000, 1000)
    cotizados = st.slider(
        "¿Cuántos años habrás cotizado a los 67?", 15, 47, 28,
        help="Suma los años que ya has cotizado y los que te quedan por trabajar. "
             "Para cobrar el 100 % hacen falta 37.")
    mensual = st.number_input("¿Cuánto puedes ahorrar al mes? (€)", 0, 5000, 100, 10)

    st.subheader("Cómo lo inviertes")
    cartera = st.select_slider("¿Cuánto riesgo aceptas?", list(m.CARTERAS), "Moderada")
    st.caption(m.MEZCLAS[cartera] + ". Más riesgo puede dar más dinero, "
               "pero también más sustos.")
    producto = st.selectbox("¿Dónde lo metes?", list(m.PRODUCTOS),
                            help="En la pestaña «Dónde ahorrar» se explica cada uno.")

    st.subheader("Las pensiones públicas")
    escenario = st.radio("¿Qué crees que pasará cuando te jubiles?",
                         list(ESCENARIOS), 1, horizontal=True,
                         help="Son supuestos para comparar, no predicciones.")
    recorte = ESCENARIOS[escenario]

    with st.expander("Ajustar más detalles"):
        inicial = st.number_input("Ahorro que ya tienes (€)", 0, 500000, 0, 1000)
        objetivo = st.slider("Parte de tu último sueldo que quieres mantener (%)",
                             50, 100, 80, 5) / 100
        edad_final = st.slider("¿Hasta qué edad quieres que dure el ahorro?", 80, 100, 90)
        comision = st.slider("Comisión anual del producto (%)", 0.0, 2.5,
                             100 * m.PRODUCTOS[producto], 0.1,
                             key=f"comision_{producto}") / 100
        inflacion = st.slider("Inflación anual (%)", 0.0, 6.0, 2.0, 0.5) / 100
        if st.toggle("Probar otra bajada de la pensión"):
            recorte = st.slider("Bajada de la pensión (%)", 0, 40, 15) / 100

# ----------------------------------------------------------------- Cálculos
r, vol = m.CARTERAS[cartera]
sim = simular(edad, r, vol, comision)
b = m.calcular_brecha(salario, edad, cotizados, recorte, objetivo, edad_final)
K = b["capital"]
necesario = m.ahorro_necesario(sim, inicial, K, 0.5)
seguro = m.ahorro_necesario(sim, inicial, K, 0.9)
prob = m.probabilidad(sim, mensual, inicial, K)
es_plan = producto.startswith("Plan")


def tarjeta_pension():
    parte = min(1, b["pension"] / b["deseado"])
    falta = (f'<div style="width:{100 * (1 - parte):.1f}%;background:{NARANJA}"></div>'
             if K > 0 else "")
    st.html(f"""<div class="tarjeta"><p class="titulo">Lo que tendrás cada mes al jubilarte</p>
<div class="barra"><div style="width:{100 * parte:.1f}%;background:{VERDE};color:#fff">
{eur(b['pension'] / 12)}</div>{falta}</div>
<div class="leyenda"><span><i class="punto" style="background:{VERDE}"></i>Pensión pública:
<b>{eur(b['pension'] / 12)}</b></span><span><i class="punto" style="background:{NARANJA}"></i>Te
falta: <b>{eur(b['brecha'] / 12)}</b></span></div>
<p class="nota">Para vivir con {eur(b['deseado'] / 12)} al mes, el {100 * objetivo:.0f} % de tu
último sueldo.</p></div>""")


def tarjeta_veredicto():
    if K <= 0:
        st.html("""<div class="tarjeta bien"><p class="titulo">La pensión pública ya cubre tu
objetivo</p><p>Con estos datos no necesitarías ahorrar por tu cuenta. Prueba qué pasa si las
pensiones bajan o si cotizas menos años.</p></div>""")
        return
    if prob >= 0.9:
        clase, titulo = "bien", "Vas muy bien"
    elif prob >= 0.5:
        clase, titulo = "medio", "Vas por buen camino, pero con poco margen"
    else:
        clase, titulo = "mal", "Con ese ahorro, lo más probable es que no llegues"
    if mensual < necesario:
        resumen = (f"Puedes ahorrar {eur(mensual)} y necesitarías {eur(necesario)}: "
                   f"<b>te faltan {eur(necesario - mensual)} al mes</b>.")
    elif mensual < seguro:
        resumen = (f"Llegas en más de la mitad de los casos. Para ir con más seguridad, "
                   f"sube a <b>{eur(seguro)} al mes</b>.")
    else:
        resumen = "Ahorras lo suficiente para llegar en casi todos los casos."
    st.html(f"""<div class="tarjeta {clase}"><p class="titulo">{titulo}</p><p>{resumen}</p>
<div class="rejilla3" style="margin-top:.8rem">
<div><span class="nota">Necesitarías al mes</span><div class="grande">{eur(necesario)}</div>
<span class="nota">para llegar en 50 de cada 100 casos</span></div>
<div><span class="nota">Para ir más seguro</span><div class="grande">{eur(seguro)}</div>
<span class="nota">para llegar en 90 de cada 100 casos</span></div>
<div><span class="nota">Con tus {eur(mensual)}</span><div class="grande">{de_cada_100(prob)}</div>
<span class="nota">de cada 100 casos llegan al objetivo</span></div></div></div>""")
    if es_plan and 12 * mensual > m.LIMITE_PLAN:
        st.warning(f"En un plan individual puedes aportar {eur(m.LIMITE_PLAN)} al año "
                   f"({eur(m.LIMITE_PLAN / 12)} al mes). El resto tendría que ir a otro "
                   "producto.")


def grafico_hucha():
    tray = m.trayectorias(sim, mensual, inicial)
    x = np.arange(edad, m.EDAD_JUBILACION + 1)
    bajo, medio, alto = np.quantile(tray, [0.1, 0.5, 0.9], axis=0)
    fig = go.Figure()
    fig.add_scatter(x=x, y=alto, line_width=0, showlegend=False, hoverinfo="skip")
    fig.add_scatter(x=x, y=bajo, fill="tonexty", fillcolor="rgba(15,118,110,0.16)",
                    line_width=0, name="8 de cada 10 casos", hoverinfo="skip")
    fig.add_scatter(x=x, y=medio, line=dict(color=VERDE, width=3), name="Caso central",
                    hovertemplate="A los %{x} años: %{y:,.0f} €<extra></extra>")
    if K > 0:
        fig.add_hline(y=K, line_dash="dash", line_color=NARANJA,
                      annotation_text=f"Necesitas {eur(K)}",
                      annotation_position="top left", annotation_font_color="#9a5204")
    fig.update_layout(height=330, separators=",.", margin=dict(l=0, r=6, t=34, b=0),
                      legend=dict(orientation="h", y=1.14, x=0), font_size=13)
    fig.update_xaxes(title="Tu edad", fixedrange=True)
    fig.update_yaxes(tickformat=",.0f", ticksuffix=" €", fixedrange=True, rangemode="tozero")
    st.markdown("**Así crecería tu hucha hasta los 67**")
    st.plotly_chart(fig, key="hucha", config=SIN_BOTONES)
    anios = m.EDAD_JUBILACION - edad
    puesto = inicial + 12 * mensual * sum((1 + m.CRECIMIENTO_SALARIO) ** t
                                          for t in range(anios))
    nominal = medio[-1] * (1 + inflacion) ** anios
    st.caption(f"En el caso central tendrías {eur(medio[-1])}, de los que {eur(puesto)} "
               f"los habrías puesto tú. Son euros de hoy: en la cuenta verías "
               f"{eur(nominal)}, pero comprarían lo mismo.")


def pestana_productos():
    st.markdown("Todos los datos son con **tu situación** y el mismo riesgo. "
                "Lo que cambia es el coste y las reglas de cada producto.")
    tarjetas = ""
    for nombre, com in m.PRODUCTOS.items():
        f = FICHAS[nombre]
        com = comision if nombre == producto else com
        n = m.ahorro_necesario(simular(edad, r, vol, com), inicial, K, 0.5)
        elegido = nombre == producto
        marca = '<span class="etiqueta">Tu elección</span>' if elegido else ""
        aviso = ""
        if nombre.startswith("Plan") and 12 * n > m.LIMITE_PLAN:
            aviso = "<p><b>Ojo:</b> supera el límite anual de aportación de un plan.</p>"
        lista = "".join(f"<p>✅ {t}</p>" for t in f["bien"])
        lista += "".join(f"<p>⚠️ {t}</p>" for t in f["mal"])
        tarjetas += f"""<div class="tarjeta {'elegido' if elegido else ''}">
<div class="fila"><span class="titulo">{nombre}</span>{marca}</div>
<p>{f['que']}</p>
<p style="margin-top:.7rem"><span class="grande" style="font-size:1.7rem">{eur(n)}</span>
al mes <span class="nota">· comisión del {num(100 * com)} %</span></p>{aviso}
<div style="margin:.6rem 0">{lista}</div>
<p class="nota"><b>Impuestos:</b> {f['impuestos']}</p></div>"""
    st.html(f'<div class="rejilla">{tarjetas}</div>')
    st.caption("Importe para llegar en 50 de cada 100 casos, sin contar impuestos, que pueden "
               "cambiar la comparación. Comisiones orientativas. No es una recomendación.")
    with st.expander("¿Cuándo se puede sacar el dinero de un plan de pensiones?"):
        st.markdown("En general, al jubilarte, en casos como enfermedad grave o paro de "
                    "larga duración, o cuando la aportación tiene al menos 10 años.")
    with st.expander("Palabras que conviene conocer"):
        st.markdown("""
- **Renta fija:** prestas dinero a un Estado o una empresa a cambio de intereses. Suele moverse menos.
- **Renta variable o bolsa:** compras una parte de empresas. Puede dar más, pero sube y baja mucho.
- **Comisión:** lo que cobran por gestionar tu dinero cada año, ganes o pierdas.
- **Inflación:** la subida de los precios. Si tu ahorro crece menos que ella, pierdes poder de compra.
""")


def pestana_cambios():
    st.markdown("**Si cambian las pensiones públicas**")
    tarjetas = ""
    for nombre, rec in ESCENARIOS.items():
        e = m.calcular_brecha(salario, edad, cotizados, rec, objetivo, edad_final)
        n = m.ahorro_necesario(sim, inicial, e["capital"])
        tarjetas += f"""<div class="tarjeta"><p class="titulo">{nombre}</p>
<p class="nota">Pensión de {eur(e['pension'] / 12)} al mes</p>
<div class="grande" style="font-size:1.8rem">{eur(n)}</div>
<p class="nota">de ahorro al mes, el {num(round(1200 * n / salario, 1))} % de tu sueldo</p></div>"""
    st.html(f'<div class="rejilla3">{tarjetas}</div>')

    if K <= 0:
        st.info("Con tus datos actuales no te falta dinero. Cambia algo para ver "
                "qué influye más.")
        return

    def ahorro_si(**cambio):
        d = {**dict(edad=edad, cot=cotizados, rec=recorte, obj=objetivo, r=r,
                    com=comision), **cambio}
        # si se empieza más tarde, el sueldo se lleva a esa edad
        s = float(m.salario_a_edad(salario, edad, d["edad"]))
        e = m.calcular_brecha(s, d["edad"], d["cot"], d["rec"], d["obj"], edad_final)
        return m.ahorro_necesario(simular(d["edad"], d["r"], vol, d["com"]),
                                  inicial, e["capital"])

    pruebas = [
        ("Que las pensiones sigan igual o bajen un 21 %", dict(rec=0.0), dict(rec=0.21)),
        ("Conformarte con 10 puntos menos de sueldo, o querer 10 más",
         dict(obj=objetivo - 0.1), dict(obj=objetivo + 0.1)),
        ("Cotizar 5 años más o 5 menos",
         dict(cot=cotizados + 5), dict(cot=max(15, cotizados - 5))),
        ("Que la inversión rinda un punto más o uno menos",
         dict(r=r + 0.01), dict(r=r - 0.01)),
        ("Pagar una comisión del 0,2 % o del 1,5 %", dict(com=0.002), dict(com=0.015)),
    ]
    if edad <= 57:
        pruebas.append(("Empezar ahora o dentro de 5 años", {}, dict(edad=edad + 5)))
    datos = sorted(((n, *sorted((ahorro_si(**x), ahorro_si(**y)))) for n, x, y in pruebas),
                   key=lambda d: d[1] - d[2])
    tope = max(max(d[2] for d in datos), 1)
    filas = "".join(f"""<div style="margin-bottom:.9rem"><div class="fila"><span>{n}</span>
<b>de {eur(lo)} a {eur(hi)}</b></div><div class="pista"><div style="left:{100 * lo / tope:.1f}%;
width:{max(1, 100 * (hi - lo) / tope):.1f}%"></div></div></div>""" for n, lo, hi in datos)
    st.markdown("**Qué influye más en lo que tendrías que ahorrar al mes**")
    st.html(f'<div class="tarjeta">{filas}<p class="nota">Cada barra cambia una sola cosa. '
            f'Cuanto más larga, más influye. Ahora necesitas {eur(necesario)} al mes.</p></div>')


def pestana_calculo():
    st.markdown(f"""
1. **Tu pensión pública.** Se estima con los 27 mejores años de los últimos 29, los años cotizados y el tope de la pensión máxima.
2. **Lo que te falta.** Lo que quieres cobrar menos esa pensión.
3. **La hucha.** Lo que necesitas tener a los {m.EDAD_JUBILACION} para cubrir esa diferencia hasta los {edad_final}: **{eur(K)}**.
4. **El ahorro al mes.** Se simulan 3.000 futuros posibles, buenos y malos, y se cuenta en cuántos llegas.

**Supuestos**
- Te jubilas a los {m.EDAD_JUBILACION}. Tu sueldo y tu ahorro suben un {num(100 * m.CRECIMIENTO_SALARIO)} % al año por encima de los precios.
- La cartera {cartera.lower()} rinde un {num(100 * r)} % al año por encima de la inflación, antes de comisiones, con una volatilidad del {num(100 * vol)} %.
- Los importes son brutos, en euros de hoy y repartidos en 12 meses.

**Por qué la hucha baja si pones más edad.** Al que tiene más años le quedan menos subidas de sueldo, así que su último sueldo es menor. Pero tiene menos tiempo y necesita ahorrar más al mes.

**Límites.** No incluye impuestos, pensión mínima ni complementos. Las rentabilidades y comisiones son provisionales. Las bajadas de la pensión son supuestos, no predicciones.
""")


# --------------------------------------------------------------- Resultados
with derecha:
    t1, t2, t3, t4 = st.tabs(["Mi resultado", "Dónde ahorrar", "¿Y si…?", "Cómo se calcula"])
    with t1:
        tarjeta_veredicto()
        tarjeta_pension()
        grafico_hucha()
    with t2:
        pestana_productos()
    with t3:
        pestana_cambios()
    with t4:
        pestana_calculo()

if K <= 0:
    corto = "<b>La pensión cubre tu objetivo</b>"
else:
    corto = f"Necesitarías <b>{eur(necesario)} al mes</b><br>"
    corto += (f"Te faltan {eur(necesario - mensual)}" if mensual < necesario
              else f"Llegas en {de_cada_100(prob)} de cada 100 casos")
# en el móvil, resumen fijo abajo para ver cómo cambia el resultado
st.html(f'<div class="resumen">{corto}</div>')
st.caption("Herramienta académica de un TFG (ADE, URJC). No es asesoramiento financiero.")
