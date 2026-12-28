"""Modelo del simulador: pensión pública, brecha y ahorro necesario.

Todo está en euros constantes (de hoy) y en términos brutos.
"""
import numpy as np

# --- Supuestos generales (revisar y citar en la memoria) ---
EDAD_JUBILACION = 67
PENSION_MAXIMA = 47034.40   # euros al año, 2026
BASE_MAXIMA = 61214.00      # euros al año, 2026: comprobar en Seguridad Social
CRECIMIENTO_SALARIO = 0.01  # crecimiento real anual del salario
RENTABILIDAD_COBRO = 0.01   # rentabilidad real de la hucha tras jubilarse

# Rentabilidad real antes de comisiones y volatilidad: PROVISIONALES
CARTERAS = {
    "Conservadora": (0.010, 0.04),
    "Moderada": (0.025, 0.09),
    "Dinámica": (0.040, 0.15),
}


# Mezcla orientativa de cada cartera: PROVISIONAL
MEZCLAS = {
    "Conservadora": "Sobre todo renta fija (bonos) y poca bolsa",
    "Moderada": "Mitad bolsa y mitad renta fija, aproximadamente",
    "Dinámica": "Sobre todo bolsa",
}

# Coste anual total de cada producto: PROVISIONAL, contrastar con CNMV y DGSFP
PRODUCTOS = {
    "Fondo indexado": 0.003,
    "Plan de pensiones indexado": 0.005,
    "Fondo de gestión activa": 0.015,
    "Plan de pensiones de gestión activa": 0.015,
}
LIMITE_PLAN = 1500  # euros al año en planes individuales


def porcentaje_pension(anios_cotizados):
    """Parte de la base reguladora que se cobra (reglas desde 2027)."""
    meses = round(anios_cotizados * 12)
    if meses < 180:  # menos de 15 años: sin pensión contributiva
        return 0.0
    extra = meses - 180
    primer_tramo = min(extra, 248) * 0.0019
    segundo_tramo = max(0, min(extra, 264) - 248) * 0.0018
    return min(1.0, 0.50 + primer_tramo + segundo_tramo)


def salario_a_edad(salario, edad, edades):
    return salario * (1 + CRECIMIENTO_SALARIO) ** (np.asarray(edades) - edad)


def pension_anual(salario, edad, anios_cotizados, recorte=0.0):
    """Pensión del primer año: 27 mejores años de los últimos 29."""
    edades = np.arange(EDAD_JUBILACION - 29, EDAD_JUBILACION)
    bases = np.minimum(salario_a_edad(salario, edad, edades), BASE_MAXIMA)
    base_reguladora = np.sort(bases)[-27:].mean()
    pension = porcentaje_pension(anios_cotizados) * base_reguladora
    return min(pension, PENSION_MAXIMA) * (1 - recorte)


def capital_necesario(brecha_anual, edad_final):
    """Hucha a los 67 para cobrar la brecha cada año hasta edad_final."""
    n, i = edad_final - EDAD_JUBILACION, RENTABILIDAD_COBRO
    return brecha_anual * (1 - (1 + i) ** -n) / i * (1 + i)


def calcular_brecha(salario, edad, anios_cotizados, recorte, objetivo, edad_final):
    ultimo_salario = salario_a_edad(salario, edad, EDAD_JUBILACION - 1)
    deseado = objetivo * ultimo_salario
    pension = pension_anual(salario, edad, anios_cotizados, recorte)
    brecha = max(0.0, deseado - pension)
    return dict(deseado=deseado, pension=pension, brecha=brecha,
                capital=capital_necesario(brecha, edad_final))


def simular(edad, rentabilidad, volatilidad, comision, n=5000, semilla=1):
    """Monte Carlo con rentabilidades anuales lognormales e independientes.

    Devuelve dos matrices (simulaciones x años):
    - aportado: valor de aportar 1 euro el primer año (crece como el salario)
    - inicial: valor de 1 euro que ya estaba ahorrado
    """
    anios = EDAD_JUBILACION - edad
    azar = np.random.default_rng(semilla).normal(size=(n, anios))
    log_r = np.log(1 + rentabilidad - comision) + volatilidad * azar
    aportado, inicial = np.zeros((n, anios + 1)), np.ones((n, anios + 1))
    for t in range(anios):
        aporte = (1 + CRECIMIENTO_SALARIO) ** t
        # el aporte se hace a mitad de año: solo rinde medio año
        aportado[:, t + 1] = (aportado[:, t] * np.exp(log_r[:, t])
                              + aporte * np.exp(log_r[:, t] / 2))
        inicial[:, t + 1] = inicial[:, t] * np.exp(log_r[:, t])
    return aportado, inicial


def trayectorias(sim, ahorro_mensual, ahorro_inicial):
    aportado, inicial = sim
    return ahorro_mensual * 12 * aportado + ahorro_inicial * inicial


def probabilidad(sim, ahorro_mensual, ahorro_inicial, capital):
    if capital <= 0:
        return 1.0
    return float((trayectorias(sim, ahorro_mensual, ahorro_inicial)[:, -1]
                  >= capital).mean())


def ahorro_necesario(sim, ahorro_inicial, capital, seguridad=0.5):
    """Ahorro mensual con el que se llega en ese porcentaje de casos."""
    if capital <= 0:
        return 0.0
    aportado, inicial = sim
    por_caso = (capital - ahorro_inicial * inicial[:, -1]) / (12 * aportado[:, -1])
    return max(0.0, float(np.quantile(por_caso, seguridad)))
