import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import modelo as m

AZUL, GRIS = "#2a6fbb", "#9aa3ad"
st.set_page_config(page_title="Simulador de jubilación", layout="wide")


def eur(x):
    return f"{x:,.0f} €".replace(",", ".")


def pct(x):
    if 0 < x < 0.01:
        return "<1 %"
    if 0.99 < x < 1:
        return ">99 %"
    return f"{100 * x:.0f} %"


def num(x):
    return f"{x:.2f}".rstrip("0").rstrip(".").replace(".", ",")


@st.cache_data
def simular(edad, rentabilidad, volatilidad, comision):
    return m.simular(edad, rentabilidad, volatilidad, comision)


st.title("¿Cuánto tendrías que ahorrar para completar tu pensión?")
st.caption("Herramienta académica de un TFG. No es asesoramiento financiero. "
           "Importes brutos, en euros de hoy y repartidos en 12 meses.")

with st.sidebar:
    st.header("Tu situación")
    edad = st.slider("Edad actual", 20, 62, 35)
    salario = st.number_input("Salario bruto anual (€)", 12000, 150000, 22000, 1000)
    cotizados = st.slider("Años que habrás cotizado a los 67", 15, 47, 28)
    objetivo = st.slider("Parte del último salario que quieres mantener (%)",
                         50, 100, 80, 5) / 100
    edad_final = st.slider("Hasta qué edad quieres que dure el ahorro", 80, 100, 90)
    st.header("Tu ahorro")
    inicial = st.number_input("Ahorro que ya tienes (€)", 0, 500000, 0, 1000)
    mensual = st.number_input("Ahorro al mes (€)", 0, 5000, 170, 10)
    cartera = st.selectbox("Cartera", list(m.CARTERAS), 1)
    st.caption(m.MEZCLAS[cartera])
    producto = st.selectbox("Producto", list(m.PRODUCTOS))
    # cada producto trae su comisión, pero se puede cambiar
    comision = st.slider("Comisión anual (%)", 0.0, 2.5, 100 * m.PRODUCTOS[producto],
                         0.1, key=f"comision_{producto}") / 100
    inflacion = st.slider("Inflación anual (%)", 0.0, 6.0, 2.0, 0.5) / 100
    st.header("La pensión pública")
    recorte = st.slider("Recorte de la pensión (%)", 0, 40, 10) / 100

if cotizados > m.EDAD_JUBILACION - 16:
    st.warning("Revisa los años cotizados: no caben en una vida laboral.")

r, vol = m.CARTERAS[cartera]
sim = simular(edad, r, vol, comision)
b = m.calcular_brecha(salario, edad, cotizados, recorte, objetivo, edad_final)
K = b["capital"]

st.subheader("1. Lo que te falta")
c = st.columns(4)
c[0].metric("Quieres al mes", eur(b["deseado"] / 12))
c[1].metric("Pensión pública al mes", eur(b["pension"] / 12))
c[2].metric("Te falta al mes", eur(b["brecha"] / 12))
c[3].metric("Hucha necesaria a los 67", eur(K),
            help=f"Dinero ahorrado a los 67 para completar la pensión hasta los {edad_final}.")

st.subheader("2. ¿Llegas con tu ahorro?")
if K <= 0:
    st.success("Con estos datos, la pensión pública ya cubre tu objetivo.")
else:
    p = m.probabilidad(sim, mensual, inicial, K)
    n50 = m.ahorro_necesario(sim, inicial, K, 0.5)
    n90 = m.ahorro_necesario(sim, inicial, K, 0.9)
    c = st.columns(3)
    c[0].metric("Probabilidad de llegar", pct(p))
    c[1].metric("Ahorro al mes para llegar en el 50 %", eur(n50))
    c[2].metric("Ahorro al mes para llegar en el 90 %", eur(n90))

tray = m.trayectorias(sim, mensual, inicial)
edades = np.arange(edad, m.EDAD_JUBILACION + 1)
bajo, medio, alto = np.quantile(tray, [0.1, 0.5, 0.9], axis=0)
fig = go.Figure()
fig.add_scatter(x=edades, y=alto, line=dict(width=0), showlegend=False, hoverinfo="skip")
fig.add_scatter(x=edades, y=bajo, fill="tonexty", fillcolor="rgba(42,111,187,0.18)",
                line=dict(width=0), name="8 de cada 10 casos", hoverinfo="skip")
fig.add_scatter(x=edades, y=medio, line=dict(color=AZUL, width=3), name="Caso central")
if K > 0:
    fig.add_hline(y=K, line_dash="dash", line_color=GRIS,
                  annotation_text="Hucha necesaria", annotation_position="top left")
fig.update_layout(height=380, xaxis_title="Edad", yaxis_title="Euros de hoy",
                  separators=",.", legend=dict(orientation="h", y=1.12),
                  margin=dict(l=10, r=10, t=30, b=10))
st.plotly_chart(fig, key="capital")
nominal = medio[-1] * (1 + inflacion) ** (m.EDAD_JUBILACION - edad)
st.caption(f"En el caso central tendrías {eur(medio[-1])} de hoy. En tu cuenta verías "
           f"{eur(nominal)}, pero con una inflación del {num(100 * inflacion)} % "
           "comprarían lo mismo.")

st.subheader("3. Dónde puedes invertir ese ahorro")
if K <= 0:
    st.write("No te falta dinero para tu objetivo, así que no hay nada que comparar.")
else:
    filas = []
    for nombre, com in m.PRODUCTOS.items():
        s = simular(edad, r, vol, com)
        n50, n90 = (m.ahorro_necesario(s, inicial, K, q) for q in (0.5, 0.9))
        plan = nombre.startswith("Plan")
        limite = "Sin límite"
        if plan:
            limite = f"{eur(m.LIMITE_PLAN)} al año"
            if 12 * n50 > m.LIMITE_PLAN:
                limite += " (no te basta)"
        filas.append({"Producto": nombre, "Comisión": f"{num(100 * com)} %",
                      "Ahorro al mes (50 %)": eur(n50),
                      "Ahorro al mes (90 %)": eur(n90),
                      "Límite de aportación": limite,
                      "Sacar el dinero": "Con restricciones" if plan else "Cuando quieras"})
    st.dataframe(pd.DataFrame(filas), hide_index=True)
    st.caption(f"Todos con la misma cartera ({cartera.lower()}) y la misma rentabilidad "
               "antes de comisiones: la diferencia es solo el coste. No incluye impuestos, "
               "que pueden cambiar la comparación, ni es una recomendación.")

st.subheader("4. Qué cambia según lo que pase con las pensiones")
filas = []
for nombre, rec in [("Reglas actuales", 0.0), ("Ajuste compartido", 0.10),
                    ("Ajuste total", 0.21)]:
    e = m.calcular_brecha(salario, edad, cotizados, rec, objetivo, edad_final)
    n = m.ahorro_necesario(sim, inicial, e["capital"])
    filas.append({"Escenario": f"{nombre} (−{100 * rec:.0f} %)" if rec else nombre,
                  "Pensión al mes": eur(e["pension"] / 12),
                  "Te falta al mes": eur(e["brecha"] / 12),
                  "Ahorro al mes (50 %)": eur(n),
                  "Parte del salario": f"{num(round(1200 * n / salario, 1))} %",
                  "Probabilidad con tu ahorro":
                      pct(m.probabilidad(sim, mensual, inicial, e["capital"]))})
st.dataframe(pd.DataFrame(filas), hide_index=True)

st.subheader("5. Qué variable pesa más")
base = dict(edad=edad, cot=cotizados, rec=recorte, obj=objetivo, r=r, com=comision)


def necesario(**cambio):
    d = {**base, **cambio}
    # si se empieza más tarde, el salario se lleva a esa edad
    s = float(m.salario_a_edad(salario, edad, d["edad"]))
    e = m.calcular_brecha(s, d["edad"], d["cot"], d["rec"], d["obj"], edad_final)
    return m.ahorro_necesario(simular(d["edad"], d["r"], vol, d["com"]),
                              inicial, e["capital"])


pruebas = [
    ("Recorte: 0 % o 21 %", dict(rec=0.0), dict(rec=0.21)),
    ("Objetivo: ±10 puntos", dict(obj=objetivo - 0.1), dict(obj=objetivo + 0.1)),
    ("Años cotizados: ±5", dict(cot=cotizados + 5), dict(cot=max(15, cotizados - 5))),
    ("Rentabilidad: ±1 punto", dict(r=r + 0.01), dict(r=r - 0.01)),
    ("Comisión: 0,2 % o 1,5 %", dict(com=0.002), dict(com=0.015)),
]
if edad <= 57:
    pruebas.append(("Empezar ahora o en 5 años", {}, dict(edad=edad + 5)))
datos = sorted(((n, *sorted((necesario(**x), necesario(**y)))) for n, x, y in pruebas),
               key=lambda d: d[2] - d[1])
fig = go.Figure(go.Bar(
    y=[d[0] for d in datos], x=[d[2] - d[1] for d in datos], base=[d[1] for d in datos],
    orientation="h", marker_color=AZUL, hoverinfo="skip",
    text=[f"{eur(d[1])} a {eur(d[2])}" for d in datos], textposition="outside",
    cliponaxis=False))
fig.add_vline(x=necesario(), line_dash="dash", line_color=GRIS)
tope = max(max(d[2] for d in datos), 1)
fig.update_layout(height=360, xaxis_title="Ahorro necesario al mes (€)", separators=",.",
                  xaxis_range=[0, tope * 1.3], margin=dict(l=10, r=10, t=10, b=10))
st.plotly_chart(fig, key="sensibilidad")
st.caption("Cada barra cambia una sola variable. La línea discontinua es tu caso, "
           "con un 50 % de probabilidad de llegar.")

with st.expander("Supuestos y límites"):
    st.markdown(f"""
- Jubilación a los {m.EDAD_JUBILACION} años, sin anticipada ni demorada.
- Pensión: 27 mejores años de los últimos 29, con el tope máximo de 2026 constante en euros de hoy.
- El salario y el ahorro mensual crecen un {num(100 * m.CRECIMIENTO_SALARIO)} % real al año.
- Rentabilidad real de la cartera {cartera.lower()}: {num(100 * r)} % antes de comisiones, con volatilidad del {num(100 * vol)} %. Valores provisionales.
- Tras la jubilación, la hucha rinde un {num(100 * m.RENTABILIDAD_COBRO)} % real.
- Las comisiones de cada producto son orientativas y provisionales.
- No incluye impuestos, pensión mínima ni complementos.
- Los recortes son escenarios de cálculo, no predicciones.
""")
