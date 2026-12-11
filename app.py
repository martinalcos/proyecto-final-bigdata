"""
App del proyecto final de Big Data.
Pregunta: ¿Qué Pokémon conviene llevar para vencer a un jefe de incursión
y cuántos jugadores hacen falta?

Para correrla:  streamlit run app.py
Los cálculos están en dps.py; aquí solo se muestran.
"""

from pathlib import Path

import streamlit as st

import dps

# ✏️ Cambien esto por sus nombres completos
INTEGRANTES = ["Martin Alcocer", "Melissa Díaz"]

st.set_page_config(page_title="¿Qué llevar a la incursión?", page_icon="⚔️", layout="wide")


# ---------------------------------------------------------------------------
# Cargar datos (se guarda en memoria para no leerlos en cada clic)
# ---------------------------------------------------------------------------
@st.cache_data
def cargar():
    return dps.cargar_datos()


@st.cache_data
def calcular(jefe, nivel_incursion, clima, nivel, oscuros, elite):
    return dps.simular(jefe, nivel_incursion, clima, nivel, cargar(), oscuros, elite)


if not (dps.CARPETA_DATOS / "pokemon_stats.json").exists():
    st.error("Faltan los datos. Corre primero:  python consultas/descargar_datos.py")
    st.stop()

datos = cargar()
archivo_fecha = dps.CARPETA_DATOS / "FECHA.txt"
fecha_datos = archivo_fecha.read_text(encoding="utf-8").strip() if archivo_fecha.exists() else "sin fecha"

# ---------------------------------------------------------------------------
# Controles (barra lateral)
# ---------------------------------------------------------------------------
st.sidebar.header("Arma tu incursión")

origen = st.sidebar.radio("¿Qué jefe?", ["Jefes actuales (según PoGoAPI)", "Cualquier Pokémon"])
if origen.startswith("Jefes actuales") and datos["jefes_actuales"]:
    opciones = {f"{j['nombre']} · {j['nivel']}": j for j in datos["jefes_actuales"]}
    elegido = opciones[st.sidebar.selectbox("Jefe de incursión", list(opciones))]
    nombre_jefe = elegido["nombre"]
    nivel_sugerido = elegido["nivel"]
else:
    nombres = sorted(datos["pokemon"]["nombre"])
    nombre_jefe = st.sidebar.selectbox("Jefe de incursión", nombres,
                                       index=nombres.index("Heatran") if "Heatran" in nombres else 0)
    nivel_sugerido = "5 estrellas (legendaria)"

niveles = list(dps.NIVELES_INCURSION)
nivel_incursion = st.sidebar.selectbox("Nivel de la incursión", niveles,
                                       index=niveles.index(nivel_sugerido))
clima_es = st.sidebar.selectbox("Clima", list(dps.CLIMAS))
nivel_atacantes = st.sidebar.select_slider("Nivel de tus atacantes",
                                           options=[20, 25, 30, 35, 40, 45, 50, 51], value=40)
jugadores = st.sidebar.slider("Jugadores en la incursión", 1, 20, 4)
criterio = st.sidebar.radio(
    "Ordenar contadores por",
    ["Equilibrio", "DPS", "TDO"],
    help="DPS = rapidez. TDO = aguante. Equilibrio = (DPS³ × TDO)^¼, da más peso a la rapidez.",
)
oscuros = st.sidebar.checkbox("Incluir Pokémon oscuros", value=True)
elite = st.sidebar.checkbox("Incluir ataques élite / legado", value=False)

# ---------------------------------------------------------------------------
# Cálculo
# ---------------------------------------------------------------------------
resultados = calcular(nombre_jefe, nivel_incursion, dps.CLIMAS[clima_es], nivel_atacantes, oscuros, elite)
top = dps.mejores(resultados, criterio, 20)
plan = dps.plan_de_incursion(top, nivel_incursion, jugadores)
mejor = top.iloc[0]
jefe = dps.buscar_pokemon(nombre_jefe, datos)
tipos_jefe = " / ".join(dps.TIPOS_ES.get(t, t) for t in jefe["type"])
texto_clima = "sin clima que potencie" if dps.CLIMAS[clima_es] is None else f"clima {clima_es.lower()}"
texto_jugadores = "1 jugador" if jugadores == 1 else f"{jugadores} jugadores"

# ---------------------------------------------------------------------------
# Pregunta y recomendación (lo primero que se ve)
# ---------------------------------------------------------------------------
st.title("¿Qué Pokémon llevar a la incursión y cuántos jugadores hacen falta?")
st.caption("Para grupos pequeños de jugadores que quieren ganar incursiones con la menor "
           "cantidad de personas. Criterio: más daño por segundo sin caer demasiado rápido.")

st.success(
    f"**Recomendación:** contra **{nombre_jefe}** ({tipos_jefe}, {nivel_incursion}, "
    f"{texto_clima}), lleven **{mejor['Atacante']}** con **{mejor['Ataque rápido']}** y "
    f"**{mejor['Ataque cargado']}**. Con un equipo de los 6 mejores a nivel {nivel_atacantes}, "
    f"hacen falta al menos **{plan['jugadores_minimos']} jugadores**."
)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Jugadores mínimos", plan["jugadores_minimos"])
c2.metric(f"Tiempo para ganar con {texto_jugadores}", f"{plan['tiempo_para_ganar']:.0f} s",
          delta=f"límite {plan['tiempo_limite']} s",
          delta_color="normal" if plan["alcanza"] else "inverse")
c3.metric("DPS del mejor contador", f"{mejor['DPS']:.1f}")
c4.metric("Vida del jefe", f"{plan['vida_jefe']:,}")

if not plan["alcanza"]:
    st.warning(f"Con {texto_jugadores} no alcanza el tiempo. Necesitan "
               f"{plan['jugadores_minimos']} o subir de nivel a sus atacantes.")

# ---------------------------------------------------------------------------
# Visualización
# ---------------------------------------------------------------------------
st.subheader("Rapidez contra aguante de los mejores contadores")
st.caption("Arriba a la derecha están los ideales: pegan rápido (DPS) y aguantan (TDO). "
           "Los 6 marcados forman el equipo recomendado.")
grafica = top.copy()
grafica["Grupo"] = ["Equipo recomendado"] * min(6, len(grafica)) + ["Otros"] * max(0, len(grafica) - 6)
st.scatter_chart(grafica, x="DPS", y="TDO", color="Grupo", size=120)

st.subheader("Los 20 mejores contadores")
st.dataframe(
    top[["Atacante", "Tipos", "Ataque rápido", "Ataque cargado", "Élite", "DPS", "TDO", "Equilibrio"]]
    .round(1),
    width="stretch", hide_index=True,
)

with st.expander("¿Cómo se calcula?"):
    st.markdown(f"""
- **Daño de un ataque** = ⌊0.5 × Poder × (Ataque / Defensa del jefe) × Multiplicadores⌋ + 1.
  Multiplicadores: efectividad de tipo, ×{dps.STAB} si el ataque es del tipo del Pokémon,
  ×{dps.BONO_CLIMA} si el clima lo potencia, ×{dps.BONO_OSCURO_ATAQUE} si es oscuro.
- **DPS**: un ciclo son los ataques rápidos necesarios para llenar la energía + un ataque cargado.
  DPS = daño del ciclo ÷ segundos del ciclo.
- **TDO** = DPS × segundos que aguanta antes de debilitarse. El daño del jefe se promedia entre
  todas sus combinaciones de ataques posibles, con {dps.RETRASO_JEFE:g} s de espera entre ataques.
- **Jugadores mínimos** = vida del jefe ÷ (DPS efectivo de un jugador × tiempo límite).
  Cada jugador lleva el equipo de 6; al caer los 6 pierde {dps.TIEMPO_REINGRESO:g} s en volver a entrar.
- Atacantes con valores individuales perfectos (15/15/15).
""")

# ---------------------------------------------------------------------------
# Datos, fecha y límites
# ---------------------------------------------------------------------------
st.subheader("Datos: fuente, fecha y límites")
st.markdown(f"""
- **Estadísticas, ataques, tipos, clima y jefes:** [PoGoAPI](https://pogoapi.net), datos de la
  comunidad obtenidos del juego. Descargados el **{fecha_datos}**.
- **Vida, multiplicador y tiempo de cada nivel de incursión:** Bulbapedia, *Raid Battle (GO)*.
- **Comparación de resultados:** [base de datos de Pokémon GO Hub](https://db.pokemongohub.net)
  (tablas de mejores contadores).
- Pokémon y Pokémon GO son marcas de The Pokémon Company, Nintendo y Scopely.
  Esta app es un proyecto escolar sin fines de lucro.
""")

st.subheader("Limitaciones y cómo podrían cambiar la recomendación")
st.markdown(f"""
- **No esquivamos ni consideramos el tiempo de animación al entrar.** En la práctica se pierde algo
  de tiempo, así que el número real de jugadores podría ser **uno más** que los {plan['jugadores_minimos']} estimados.
- **Los ataques del jefe son aleatorios** y aquí se promedian. Si al jefe le toca un ataque muy eficaz contra
  {mejor['Atacante']}, ese atacante aguanta menos y conviene uno más resistente (ordenen por TDO).
- **Suponemos que todos llevan los 6 mejores a nivel {nivel_atacantes} y con valores perfectos.** Un grupo con
  Pokémon más débiles necesitará más jugadores: prueben el control de nivel.
- **Los datos de PoGoAPI pueden ir atrasados** frente a la última actualización del juego (ataques
  rebalanceados, jefes nuevos). Por eso se puede elegir cualquier Pokémon como jefe.
- **No incluimos Mega Evoluciones, Dinamax, bonos de amistad ni el estado “enfurecido” de los jefes oscuros.**
  Las Megas aumentan el daño de todo el grupo, así que podrían bajar los jugadores necesarios.
""")

st.divider()
st.caption("Equipo: " + " · ".join(INTEGRANTES) + " · Big Data · Universidad Marista de Mérida")
