"""
App del proyecto final de Big Data: DPS Raid Planner.
Pregunta: ¿Qué Pokémon conviene llevar para vencer a un jefe de incursión
y cuántos jugadores hacen falta?

Para correrla:  streamlit run app.py
Los cálculos están en dps.py; aquí solo se muestran.
El diseño (colores, letras, tarjetas) está en estilos.css.
"""

import itertools
from html import escape
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

import dps
import incursiones
from iconos_tipos import svg_tipo

# ✏️ Cambien esto por sus nombres completos
INTEGRANTES = ["Martin Alcocer", "Melissa Díaz"]

st.set_page_config(page_title="DPS Raid Planner", page_icon=":material/swords:", layout="wide")

# Diseño: se lee el archivo estilos.css y se aplica a toda la página
CSS = (Path(__file__).resolve().parent / "estilos.css").read_text(encoding="utf-8")
st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)

# Colores de la paleta
ROSA = "#E8336B"
COLORES_EQUIPO = ["#E8336B", "#F2A65A", "#B44FE0", "#E040A0", "#D9B36A", "#C9503A"]
COLOR_OTROS = "#5B64A8"
COLOR_TIPO = {
    "Normal": "#9FA19F", "Lucha": "#FF8000", "Volador": "#81B9EF", "Veneno": "#9141CB",
    "Tierra": "#915121", "Roca": "#AFA981", "Bicho": "#91A119", "Fantasma": "#704170",
    "Acero": "#60A1B8", "Fuego": "#E62829", "Agua": "#2980EF", "Planta": "#3FA129",
    "Eléctrico": "#FAC000", "Psíquico": "#EF4179", "Hielo": "#3DCEF3", "Dragón": "#5060E1",
    "Siniestro": "#624D4E", "Hada": "#EF70EF",
}


VACIO = "Elige un Pokémon"


def icono(nombre):
    """Ícono de Google Material Symbols."""
    return f'<span class="material-symbols-rounded">{nombre}</span>'


# Íconos que distinguen a las Megas y a los oscuros (no se repiten con los de tipos)
_contador_mega = itertools.count()


def icono_oscuro():
    """Ícono Oscuro (llama con dos flamas pequeñas a los lados), dibujado en SVG."""
    return (
        '<svg class="icono-oscuro" viewBox="0 0 24 24" aria-label="Oscuro" role="img"><title>Oscuro</title>'
        '<g fill="currentColor">'
        # Llama principal
        '<path d="M12.2 0.8 C 8.6 3.6, 8.4 7.2, 9.4 10.2 C 8.2 9.6, 7.4 8.6, 7 7.4 C 5.1 10, 4.8 13.4, 5.8 16.2 '
        'C 6.2 17.4, 5.6 18.4, 4 18.9 C 6.3 19.3, 7.5 20.6, 8.1 22.4 C 11.2 22.6, 14.3 21.7, 16.6 19.2 '
        'C 19.7 16, 19.6 12.1, 17 9.8 C 17.3 11.3, 16.9 12.4, 16.1 13 C 16.6 9.8, 15.6 6.6, 13.2 5 '
        'C 12.1 4, 11.8 2.4, 12.2 0.8 Z"/>'
        # Flama izquierda
        '<path d="M7.1 2.9 C 4.5 3.6, 3 5.6, 3.5 8 C 3.8 9.1, 4.5 9.8, 5.1 10.3 C 5.4 8.9, 6 7.8, 6.8 7 '
        'C 5.9 6.1, 5.8 4.4, 7.1 2.9 Z"/>'
        # Flama de abajo a la derecha
        '<path d="M21 16.4 C 19.6 18.4, 17.6 19.5, 15.6 20.5 C 15.1 21.4, 15 22.4, 15.2 23.2 '
        'C 18 22.7, 20.6 21.1, 21.4 18.7 C 21.6 17.9, 21.4 17.1, 21 16.4 Z"/>'
        '</g></svg>'
    )


# Ícono Mega: flama en S con borde grueso y tres barras diagonales, en arcoíris
# (inspirado en el de db.pokemongohub.net, dibujado de cero en SVG).
_MEGA_CONTORNO = ("M16.8 1 C 11 2.4, 4.4 5.4, 4.2 10 C 4 13.6, 6.6 17.4, 7.2 23 "
                  "C 13 21.6, 19.6 18.6, 19.8 14 C 20 10.4, 17.4 6.6, 16.8 1 Z")
_MEGA_HUECO = ("M15 5.2 C 11.6 6.4, 6.8 8, 6.7 10.4 C 6.6 13, 8.4 15.8, 9 18.8 "
               "C 12.4 17.6, 17.2 16, 17.3 13.6 C 17.4 11, 15.6 8.2, 15 5.2 Z")
_MEGA_ARCOIRIS = (("0", "#E040FB"), (".3", "#3D7BFF"), (".55", "#2EE6A0"), (".78", "#9BE52E"), ("1", "#FFC233"))


def icono_mega():
    """Ícono Mega en SVG. Cada copia lleva ids propios para su degradado, recorte y máscara."""
    n = next(_contador_mega)
    barras = "".join(f'<line x1="0" y1="{c - 5}" x2="24" y2="{c + 5}"/>' for c in (7.4, 12, 16.6))
    paradas = "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in _MEGA_ARCOIRIS)
    return (
        f'<svg class="icono-mega" viewBox="0 0 24 24" aria-label="Megaevolución" role="img">'
        f'<title>Megaevolución</title><defs>'
        f'<linearGradient id="mega-color-{n}" x1="0.6" y1="0" x2="0.4" y2="1">{paradas}</linearGradient>'
        f'<clipPath id="mega-hueco-{n}"><path d="{_MEGA_HUECO}"/></clipPath>'
        f'<mask id="mega-mascara-{n}"><path d="{_MEGA_CONTORNO}" fill="#fff"/><path d="{_MEGA_HUECO}" fill="#000"/>'
        f'<g clip-path="url(#mega-hueco-{n})" stroke="#fff" stroke-width="2">{barras}</g></mask></defs>'
        f'<rect width="24" height="24" fill="url(#mega-color-{n})" mask="url(#mega-mascara-{n})"/></svg>'
    )


def numero_html(nombre_icono, valor, unidad, etiqueta, detalle="", destacado=False):
    """Cuadro con un dato: ícono, número grande, qué es y (opcional) una nota chica."""
    clase = "numero destacado" if destacado else "numero"
    unidad = f'<span class="unidad">{unidad}</span>' if unidad else ""
    detalle = f'<small>{escape(detalle)}</small>' if detalle else ""
    return (f'<div class="{clase}"><span class="valor">{valor}{unidad}</span>'
            f'<span class="etiqueta">{icono(nombre_icono)}<span>{escape(etiqueta)}{detalle}</span></span></div>')


def tipos_html(tipos):
    """«Fuego / Volador» -> cada tipo con su círculo de color e ícono, uno debajo del otro."""
    partes = []
    for tipo in tipos.split(" / "):
        color = COLOR_TIPO.get(tipo, COLOR_OTROS)
        partes.append(f'<span class="tipo-tabla"><span class="circulo-tipo" style="background:{color}">'
                      f'{svg_tipo(tipo, color)}</span>{escape(tipo)}</span>')
    return "".join(partes)


def nombre_html(atacante):
    """
    Nombre del atacante para tablas y tarjetas:
    - Mega:   ícono Mega + «Mega Mewtwo Y»
    - Oscuro: «Moltres» y, en la línea de abajo, ícono + «Oscuro»
    """
    if atacante.endswith(dps.SUFIJO_OSCURO):
        nombre = atacante[:-len(dps.SUFIJO_OSCURO)]
        return (f'{escape(nombre)}<br><span class="etiqueta-oscuro">'
                f'{icono_oscuro()}Oscuro</span>')
    if atacante.startswith(("Mega ", "Primal ")):
        return f'{icono_mega()}{escape(atacante)}'
    return escape(atacante)


def borrar_filtros():
    """Regresa todos los controles de «Arma tu incursión» a sus valores iniciales."""
    for clave in list(st.session_state):
        if clave.startswith("f_jefe_"):
            del st.session_state[clave]
    st.session_state.update(st.session_state["filtros_iniciales"])


def borrar_equipo():
    """Vacía los 6 espacios de «Mi equipo»."""
    for clave in list(st.session_state):
        if clave.startswith(("mi_rap_", "mi_car_")):
            del st.session_state[clave]
    for i in range(dps.POKEMON_POR_EQUIPO):
        st.session_state[f"mi_poke_{i}"] = VACIO
        st.session_state[f"mi_nivel_{i}"] = 40.0
        st.session_state[f"mi_osc_{i}"] = False


def encabezado(nombre_icono, texto):
    st.markdown(f'<div class="encabezado">{icono(nombre_icono)}<span>{texto}</span></div>',
                unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Cargar datos (se guarda en memoria para no leerlos en cada clic)
# ---------------------------------------------------------------------------
@st.cache_data
def cargar():
    return dps.cargar_datos()


@st.cache_data(ttl=60 * 60, show_spinner="Buscando las incursiones vigentes…")
def cargar_vigentes():
    """Jefes de incursión de hoy (LeekDuck; si falla, Serebii o Pokebase). Se vuelve a consultar cada hora."""
    return incursiones.jefes_vigentes(frozenset(cargar()["pokemon"]["nombre"]))


@st.cache_data
def calcular(jefe, nivel_incursion, clima, nivel, oscuros, elite, megas):
    return dps.simular(jefe, nivel_incursion, clima, nivel, cargar(), oscuros, elite, megas)


if not (dps.CARPETA_DATOS / "pokemon_stats.json").exists():
    st.error("Faltan los datos. Corre primero:  python consultas/descargar_datos.py")
    st.stop()

datos = cargar()
archivo_fecha = dps.CARPETA_DATOS / "FECHA.txt"
fecha_datos = archivo_fecha.read_text(encoding="utf-8").strip() if archivo_fecha.exists() else "sin fecha"

# ---------------------------------------------------------------------------
# Encabezado
# ---------------------------------------------------------------------------
st.markdown(f"""
<div class="cabecera">
  <div class="cabecera-izquierda">
    <div class="titulo">{icono("swords")}<h1>DPS Raid Planner</h1></div>
    <p class="pregunta">¿Qué Pokémon llevar a la incursión y cuántos jugadores hacen falta?</p>
  </div>
  <div class="cabecera-derecha">
    <p class="descripcion">Para grupos pequeños de jugadores que quieren ganar incursiones con la menor
    cantidad de personas. Criterio: más daño por segundo sin caer demasiado rápido.</p>
    <a class="boton-degradado" href="#datos">Datos y limitaciones{icono("arrow_downward")}</a>
  </div>
</div>
""", unsafe_allow_html=True)

# Fila 1: tres tarjetas del mismo ancho y la misma altura (controles, recomendación y tipos)
col_controles, col_recomendacion, col_tipos = st.columns(3, gap="medium")

# ---------------------------------------------------------------------------
# Columna 1: controles
# ---------------------------------------------------------------------------
with col_controles:
    with st.container(border=True, key="tarjeta_controles"):
        encabezado("tune", "Arma tu incursión")

        with st.container(key="selector_rosa"):
            # Incursiones vigentes. Si no se pudo consultar ninguna fuente, se usa la lista de PoGoAPI.
            vigentes = cargar_vigentes()
            if vigentes:
                jefes_hoy = vigentes["jefes"]
                fuente_vigentes = f"según {vigentes['fuente']} (consultado el {vigentes['fecha']})"
            else:
                jefes_hoy = [dict(j, oscuro=False) for j in datos["jefes_actuales"]]
                fuente_vigentes = "según PoGoAPI (puede estar atrasado)"
            # Niveles de menor a mayor dificultad (según la vida del jefe)
            niveles = sorted(dps.NIVELES_INCURSION, key=lambda n: dps.NIVELES_INCURSION[n]["vida"])
            # Vigentes en orden alfabético; la versión oscura justo después de la normal
            vigentes_por_nivel = {
                n: sorted((j for j in jefes_hoy if j["nivel"] == n), key=lambda j: (j["nombre"].casefold(), j["oscuro"]))
                for n in niveles
            }
            # Empieza en 5 estrellas si hay legendarias vigentes; si no, en el nivel más alto que tenga jefes
            nivel_inicial = next((n for n in ["5 estrellas (legendaria)"] + niveles[::-1] if vigentes_por_nivel[n]),
                                 "5 estrellas (legendaria)")
            st.session_state["filtros_iniciales"] = {
                "f_nivel_inc": nivel_inicial, "f_clima": list(dps.CLIMAS)[0], "f_jugadores": 4,
                "f_nivel": 40, "f_criterio": "Equilibrio", "f_oscuros": True, "f_elite": False, "f_megas": True,
            }

            # 1) Nivel de la incursión (dice cuántos jefes vigentes tiene cada nivel)
            def texto_nivel(n):
                k = len(vigentes_por_nivel[n])
                return f"{n} · {k} vigente{'s' if k != 1 else ''}" if k else n
            nivel_incursion = st.selectbox(":material/star: Nivel de la incursión", niveles, key="f_nivel_inc",
                                           index=niveles.index(nivel_inicial), format_func=texto_nivel)

            # 2) Jefe, filtrado por el nivel: primero los vigentes de ese nivel (●) y después los demás
            #    Pokémon que pueden salir en ese nivel (Megas solo en niveles Mega, y al revés).
            opciones_jefe = {}
            for j in vigentes_por_nivel[nivel_incursion]:
                opciones_jefe[f"● {j['nombre']}{' oscuro' if j['oscuro'] else ''}"] = j["nombre"]
            pokemon = datos["pokemon"]
            if nivel_incursion in ("Mega", "Mega legendaria / Primigenia"):
                posibles = pokemon[pokemon["nivel_jefe"] == nivel_incursion]["nombre"]
            else:
                posibles = pokemon[~pokemon["mega"]]["nombre"]
            for nombre in sorted(posibles, key=str.casefold):
                opciones_jefe.setdefault(nombre, nombre)
            lista_jefes = list(opciones_jefe)
            ayuda_jefe = (f"Solo jefes de «{nivel_incursion}». ● = incursiones vigentes {fuente_vigentes}. "
                          "Después vienen otros Pokémon que podrían salir en este nivel; también puedes escribir el nombre.")
            nombre_jefe = opciones_jefe[
                st.selectbox(":material/skull: Elige al jefe de incursión", lista_jefes, index=0,
                             key=f"f_jefe_{nivel_incursion}", help=ayuda_jefe)
            ]

            clima_es = st.selectbox(":material/partly_cloudy_day: Clima", list(dps.CLIMAS), key="f_clima")

        st.divider()
        with st.container(key="selector_azul"):
            # Valores cortos: van lado a lado para que la tarjeta no crezca de más
            c_jug, c_niv = st.columns(2, gap="small")
            with c_jug:
                jugadores = st.selectbox(":material/person: Jugadores", list(range(1, 21)), index=3, key="f_jugadores")
            with c_niv:
                nivel_atacantes = st.selectbox(":material/speed: Nivel Pokémon",
                                               [20, 25, 30, 35, 40, 45, 50, 51], index=4, key="f_nivel")

        st.divider()
        criterio = st.radio(
            "Ordenar por:",
            ["Equilibrio", "DPS", "TDO"],
            key="f_criterio",
            horizontal=True,
            help="DPS = rapidez. TDO = aguante. Equilibrio = (DPS³ × TDO)^¼, da más peso a la rapidez.",
        )
        oscuros = st.checkbox("Incluir Pokémon oscuros", value=True, key="f_oscuros")
        elite = st.checkbox("Incluir ataques Élite/Legado", value=False, key="f_elite")
        megas = st.checkbox("Incluir Megaevoluciones (1 por jugador)", value=True, key="f_megas",
                            help="Cada jugador solo puede tener 1 Mega activa, así que el equipo lleva como "
                                 "máximo 1. La Mega sube el daño de todo el grupo.")

        st.button("Borrar filtros", icon=":material/restart_alt:", on_click=borrar_filtros,
                  key="boton_borrar", width="stretch")

# ---------------------------------------------------------------------------
# Cálculo
# ---------------------------------------------------------------------------
resultados = calcular(nombre_jefe, nivel_incursion, dps.CLIMAS[clima_es], nivel_atacantes, oscuros, elite, megas)
# Equipo de 6 con máximo 1 Mega; `top` ya trae el bono de esa Mega aplicado a todos
top, mega_equipo = dps.equipo_recomendado(resultados, criterio, nivel_incursion, datos, 20)
plan = dps.plan_de_incursion(top, nivel_incursion, jugadores)
mejor = top.iloc[0]
jefe = dps.buscar_pokemon(nombre_jefe, datos)
tipos_jefe = " / ".join(dps.TIPOS_ES.get(t, t) for t in jefe["type"])
texto_clima = "sin clima que potencie" if dps.CLIMAS[clima_es] is None else f"clima {clima_es.lower()}"
texto_jugadores = "1 jugador" if jugadores == 1 else f"{jugadores} jugadores"
equipo = top.head(dps.POKEMON_POR_EQUIPO)

# ---------------------------------------------------------------------------
# Columna 2: recomendación y números clave
# ---------------------------------------------------------------------------
with col_recomendacion:
    with st.container(border=True, key="tarjeta_recomendacion"):
        encabezado("lightbulb", "Recomendación")
        minimos = plan["jugadores_minimos"]
        st.markdown(f"""
<p class="recomendacion">Contra <b>{escape(nombre_jefe)}</b> ({tipos_jefe}, {nivel_incursion},
{texto_clima}), lleven <b class="rosa">{escape(mejor['Atacante'])}</b> con
<b>{escape(mejor['Ataque rápido'])}</b> y <b>{escape(mejor['Ataque cargado'])}</b>.
Con un equipo de los 6 mejores a nivel {nivel_atacantes}, hacen falta al menos
<b class="rosa">{minimos} jugador{'es' if minimos != 1 else ''}</b>.</p>
""", unsafe_allow_html=True)

        if mega_equipo:
            tipos_mega = dps.tipos_bono_mega(mega_equipo, datos)
            texto_tipos = " / ".join(dps.TIPOS_ES.get(t, t) for t in tipos_mega)
            st.markdown(f'<p class="nota-mega">{icono_mega()} Cada jugador lleva <b>1 Mega</b> (solo se puede '
                        f'tener una activa): <b>{escape(mega_equipo)}</b>. Mientras está en la incursión, '
                        f'los ataques de tipo {texto_tipos} de todo el grupo pegan ×{dps.BONO_MEGA_MISMO_TIPO:g} '
                        f'y los demás ×{dps.BONO_MEGA_OTRO_TIPO:g}.</p>', unsafe_allow_html=True)

        if not plan["alcanza"]:
            st.markdown(f'<p class="aviso">{icono("warning")} Con {texto_jugadores} no alcanza el tiempo. '
                        f'Necesitan {minimos} o subir de nivel a sus Pokémon.</p>', unsafe_allow_html=True)

        st.markdown(f"""
<hr class="separador">
<div class="numeros">
  {numero_html("group", minimos, "", "Mínimo de jugadores", destacado=True)}
  {numero_html("timer", f"{plan['tiempo_para_ganar']:.0f}", "s", "Tiempo para ganar",
               f"con {texto_jugadores} · límite {plan['tiempo_limite']} s")}
  {numero_html("bolt", f"{mejor['DPS']:.1f}", "", "DPS del mejor contador")}
  {numero_html("favorite", f"{plan['vida_jefe']:,}", "", "Vida del jefe")}
</div>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Columna 3: tipos de ataque que funcionan (y los que hay que evitar) contra el jefe
# ---------------------------------------------------------------------------
with col_tipos:
    with st.container(border=True, key="tarjeta_tipos"):
        encabezado("target", "Tipos que funcionan")
        tipos = dps.tipos_contra_jefe(nombre_jefe, dps.CLIMAS[clima_es], datos)

        def insignias(lista):
            html = ""
            for nombre_tipo, mult, por_clima in lista:
                color = COLOR_TIPO.get(nombre_tipo, COLOR_OTROS)
                extra = f'<span class="clima" title="Potenciado por el clima">{icono("cloud")}</span>' if por_clima else ""
                html += (f'<div class="tipo"><span class="simbolo" style="background:{color}">'
                         f'{svg_tipo(nombre_tipo, color)}</span>'
                         f'<span class="nombre-tipo">{nombre_tipo}{extra}</span>'
                         f'<span class="mult">×{mult:.2f}</span></div>')
            return html

        buenos = [t for t in tipos if t[1] > 1]
        malos = [t for t in tipos if t[1] < 1]
        st.markdown(f"""
<p class="subtitulo-tipos">Llevar ataques de estos tipos (hacen más daño a {escape(nombre_jefe)}):</p>
<div class="tipos">{insignias(buenos)}</div>
<p class="subtitulo-tipos">Evitar (hacen menos daño):</p>
<div class="tipos evitar">{insignias(malos)}</div>
""", unsafe_allow_html=True)
        if dps.CLIMAS[clima_es]:
            st.markdown(f'<p class="nota-tabla">{icono("cloud")} = potenciado por el clima {clima_es.lower()} (×{dps.BONO_CLIMA}).</p>',
                        unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Fila 2: equipo recomendado (6 mejores) junto a la gráfica; abajo la tabla completa
# ---------------------------------------------------------------------------
with st.container(border=True, key="tarjeta_contadores"):
    encabezado("emoji_events", "Equipo recomendado")
    c_podio, c_grafica = st.columns(2, gap="large")
    with c_podio:
        tarjetas = ""
        for i, (_, fila) in enumerate(equipo.iterrows()):
            tipos = fila["Tipos"].split(" / ")
            c1 = COLOR_TIPO.get(tipos[0], COLOR_OTROS)
            c2 = COLOR_TIPO.get(tipos[-1], c1)
            tarjetas += f"""
<div class="contador">
  <div class="circulo" style="background: linear-gradient(135deg, {c1}, {c2}); border-color: {COLORES_EQUIPO[i]};">
    <span class="lugar">#{i + 1}</span><span class="dps">{fila['DPS']:.1f}</span><span class="mini">DPS</span>
  </div>
  <span class="nombre">{nombre_html(fila['Atacante'])}</span>
  <span class="ataques">{escape(fila['Ataque rápido'])} · {escape(fila['Ataque cargado'])}</span>
</div>"""
        st.markdown(f'<div class="contadores podio">{tarjetas}</div>', unsafe_allow_html=True)
    with c_grafica:
        with st.container(key="panel_grafica"):
            st.markdown(f"""
<div class="titulo-grafica">{icono("scatter_plot")}<div>
  <h3>Rapidez contra aguante</h3>
  <p>Arriba a la derecha están los ideales: pegan rápido (DPS) y aguantan (TDO).
  Los 6 de color forman el equipo recomendado.</p>
</div></div>
""", unsafe_allow_html=True)
            grafica = top[["Atacante", "Ataque rápido", "Ataque cargado", "DPS", "TDO"]].copy()
            grafica["DPS"] = grafica["DPS"].round(1)
            grafica["TDO"] = grafica["TDO"].round(0)
            grafica["Color"] = (COLORES_EQUIPO[:len(equipo)] + [COLOR_OTROS] * len(grafica))[:len(grafica)]
            grafica["Tamaño"] = [260] * len(equipo) + [110] * (len(grafica) - len(equipo))
            puntos = (
                alt.Chart(grafica.iloc[::-1])  # el equipo se dibuja encima
                .mark_circle(opacity=1)
                .encode(
                    x=alt.X("DPS:Q", scale=alt.Scale(zero=False, nice=True)),
                    y=alt.Y("TDO:Q", scale=alt.Scale(zero=False, nice=True)),
                    color=alt.Color("Color:N", scale=None),
                    size=alt.Size("Tamaño:Q", scale=None),
                    tooltip=["Atacante", "Ataque rápido", "Ataque cargado", "DPS", "TDO"],
                )
                .properties(height=300)
                .configure(background="transparent", font="Outfit")
                .configure_view(stroke=None)
                .configure_axis(gridColor="#2E3672", domainColor="#3A427F", tickColor="#3A427F",
                                labelColor="#9AA0D0", titleColor="#C7CBEA", labelFontSize=12, titleFontSize=13)
            )
            st.altair_chart(puntos, theme=None, width="stretch")

# Tabla de los 20 mejores, a todo lo ancho para que respire
with st.container(border=True, key="tarjeta_tabla"):
    encabezado("format_list_numbered", "Los 20 mejores contadores")
    # Interruptor: con o sin el "empujón" que la Mega del equipo le da a todo el grupo
    con_empujon = st.toggle(
        "Con empujón de la Mega", value=True, key="empujon_mega", disabled=not mega_equipo,
        help="Encendido: cada Pokémon pega con el bono de la Mega del equipo (así se juega). "
             "Apagado: cada Pokémon se calcula solo, sin bono, como en PoGoHub.",
    )
    tabla_top = top if (con_empujon and mega_equipo) else dps.mejores(resultados, criterio, 20)
    filas = ""
    for i, (_, f) in enumerate(tabla_top.iterrows()):
        estrella = " ★" if f["Élite"] else ""
        filas += (f"<tr><td>{i + 1}</td><td><b>{nombre_html(f['Atacante'])}</b></td><td>{tipos_html(f['Tipos'])}</td>"
                  f"<td>{escape(f['Ataque rápido'])}</td><td>{escape(f['Ataque cargado'])}{estrella}</td>"
                  f"<td>{f['DPS']:.1f}</td><td>{f['TDO']:.0f}</td><td>{f['Equilibrio']:.1f}</td></tr>")
    if not mega_equipo:
        nota_empujon = "Sin Mega en el equipo: no hay empujón."
    elif con_empujon:
        nota_empujon = f"Con el empujón de {escape(mega_equipo)}: así pegan en la incursión."
    else:
        nota_empujon = "Sin empujón: cada Pokémon calculado solo, como en PoGoHub."
    st.markdown(f"""
<div class="tabla tabla-top">
<table>
<thead><tr><th>#</th><th>Atacante</th><th>Tipos</th><th>Ataque rápido</th><th>Ataque cargado</th>
<th>DPS</th><th>TDO</th><th>Equilibrio</th></tr></thead>
<tbody>{filas}</tbody>
</table>
</div>
<p class="nota-tabla">Ordenados por «{criterio}». ★ = ataque élite o legado. {nota_empujon}</p>
""", unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Mi equipo: el jugador elige sus Pokémon, niveles y ataques
# ---------------------------------------------------------------------------
with st.container(border=True, key="tarjeta_equipo"):
    encabezado("backpack", "Mi equipo")
    st.markdown(f'<p class="nota-equipo">Elige hasta 6 de tus Pokémon, con su nivel y sus ataques. '
                f'La app te dice en qué orden llevarlos y si alcanza el tiempo contra '
                f'<b>{escape(nombre_jefe)}</b> con {texto_jugadores}.</p>', unsafe_allow_html=True)

    nombres_pokemon = [VACIO] + sorted(datos["pokemon"]["nombre"], key=str.casefold)
    # Ataques que el modelo considera mejores para cada Pokémon contra este jefe (para preseleccionarlos)
    mejor_de_cada_uno = resultados.sort_values(criterio, ascending=False).drop_duplicates("Atacante")
    mejores_ataques = {f["Atacante"]: (f["Ataque rápido"], f["Ataque cargado"]) for _, f in mejor_de_cada_uno.iterrows()}

    def ordenar_ataques(normales, elite, validos):
        """Primero los ataques normales y después los élite (★), cada grupo en orden alfabético."""
        normales = sorted({m for m in normales if m in validos}, key=str.casefold)
        return normales + sorted({m for m in elite if m in validos and m not in normales}, key=str.casefold)
    def ranura(i):
        """Un espacio del equipo: Pokémon; nivel y oscuro; ataque rápido; ataque cargado."""
        nombre = st.selectbox(f"Pokémon {i + 1}", nombres_pokemon, key=f"mi_poke_{i}")
        if nombre == VACIO:
            return None
        poke = dps.buscar_pokemon(nombre, datos)
        c_nivel, c_oscuro = st.columns([1, 1], gap="small", vertical_alignment="bottom")
        nivel = c_nivel.number_input("Nivel", min_value=1.0, max_value=51.0, value=40.0, step=0.5,
                                     key=f"mi_nivel_{i}")
        puede_ser_oscuro = poke["pokemon_id"] in datos["oscuros"] and poke["form"] == "Normal"
        oscuro = c_oscuro.checkbox("Oscuro", key=f"mi_osc_{i}", disabled=not puede_ser_oscuro)
        # Ataques que puede aprender (★ = élite o legado)
        rapidos = ordenar_ataques(poke["fast_moves"], poke["elite_fast_moves"], datos["rapidos"])
        cargados = ordenar_ataques(poke["charged_moves"], poke["elite_charged_moves"], datos["cargados"])
        mejor_r, mejor_c = mejores_ataques.get(nombre, (None, None))
        if not rapidos or not cargados:
            st.caption("Sin ataques en los datos")
            return None
        estrella = lambda m, elite: f"{m} ★" if m in elite else m
        rapido = st.selectbox("Ataque rápido", rapidos, key=f"mi_rap_{i}_{nombre}",
                              index=rapidos.index(mejor_r) if mejor_r in rapidos else 0,
                              format_func=lambda m: estrella(m, poke["elite_fast_moves"]))
        cargado = st.selectbox("Ataque cargado", cargados, key=f"mi_car_{i}_{nombre}",
                               index=cargados.index(mejor_c) if mejor_c in cargados else 0,
                               format_func=lambda m: estrella(m, poke["elite_charged_moves"]))
        return {"nombre": nombre, "nivel": nivel, "rapido": rapido, "cargado": cargado,
                "oscuro": oscuro and puede_ser_oscuro, "mega": bool(poke["mega"])}

    # Los 6 espacios en rejilla de 3 x 2 (en celular, uno debajo del otro)
    elegidos = []
    for fila in range(0, dps.POKEMON_POR_EQUIPO, 3):
        for i, col in zip(range(fila, fila + 3), st.columns(3, gap="medium")):
            with col, st.container(key=f"ranura_{i}"):
                elegido = ranura(i)
                if elegido:
                    elegidos.append(elegido)

    # Solo se puede tener 1 Mega activa: si eligieron más, cuenta la primera
    mis_megas = [p["nombre"] for p in elegidos if p["mega"]]
    if len(mis_megas) > 1:
        st.markdown(f'<p class="aviso">{icono("warning")} Solo puedes tener <b>1 Mega activa</b>. Contamos '
                    f'{escape(mis_megas[0])} y dejamos fuera a {escape(", ".join(mis_megas[1:]))}.</p>',
                    unsafe_allow_html=True)
        elegidos = [p for p in elegidos if not p["mega"] or p["nombre"] == mis_megas[0]]
    mi_bono = dps.tipos_bono_mega(mis_megas[0], datos) if mis_megas else None
    mis_pokemon = [dps.evaluar_pokemon(p["nombre"], p["nivel"], p["rapido"], p["cargado"], p["oscuro"],
                                       nombre_jefe, nivel_incursion, dps.CLIMAS[clima_es], datos, mi_bono)
                   for p in elegidos]

    st.button("Borrar mi equipo", icon=":material/delete:", on_click=borrar_equipo, key="boton_borrar_equipo")

    if mis_pokemon:
        mi_equipo = pd.DataFrame(mis_pokemon).sort_values(criterio, ascending=False).reset_index(drop=True)
        mi_plan = dps.plan_de_incursion(mi_equipo, nivel_incursion, jugadores)
        porcentaje = 100 * mi_plan["dps_por_jugador"] / plan["dps_por_jugador"]

        if mi_plan["alcanza"]:
            margen = mi_plan["tiempo_limite"] - mi_plan["tiempo_para_ganar"]
            veredicto = (f'<p class="veredicto si">{icono("check_circle")} <b>Sí alcanza.</b> Con tu equipo y '
                         f'{texto_jugadores}, ganan en unos <b>{mi_plan["tiempo_para_ganar"]:.0f} s</b> '
                         f'y sobran <b>{margen:.0f} s</b> del límite.</p>')
        else:
            veredicto = (f'<p class="veredicto no">{icono("cancel")} <b>No alcanza.</b> Con tu equipo y '
                         f'{texto_jugadores} tardarían unos <b>{mi_plan["tiempo_para_ganar"]:.0f} s</b> y el límite '
                         f'es {mi_plan["tiempo_limite"]} s. Necesitan al menos '
                         f'<b>{mi_plan["jugadores_minimos"]} jugadores</b> con un equipo como el tuyo.</p>')

        c_tabla, c_veredicto = st.columns([1.6, 1], gap="medium")
        with c_tabla:
            filas = ""
            for j, f in mi_equipo.iterrows():
                filas += (f"<tr><td>{j + 1}</td><td><b>{nombre_html(f['Atacante'])}</b></td><td>{f['Nivel']:g}</td>"
                          f"<td>{escape(f['Ataque rápido'])}</td><td>{escape(f['Ataque cargado'])}</td>"
                          f"<td>{f['DPS']:.1f}</td><td>{f['TDO']:.0f}</td></tr>")
            st.markdown(f"""
<p class="subtitulo-tipos">Orden de batalla (el #1 entra primero), según «{criterio}»:</p>
<div class="tabla tabla-equipo"><table>
<thead><tr><th>#</th><th>Pokémon</th><th>Nivel</th><th>Ataque rápido</th><th>Ataque cargado</th><th>DPS</th><th>TDO</th></tr></thead>
<tbody>{filas}</tbody></table></div>
""", unsafe_allow_html=True)
        with c_veredicto:
            st.markdown(f"""
{veredicto}
<div class="numeros">
  {numero_html("group", mi_plan['jugadores_minimos'], "", "Jugadores mínimos con tu equipo", destacado=True)}
  {numero_html("percent", f"{porcentaje:.0f}", "%", "Del daño del equipo recomendado")}
</div>
""", unsafe_allow_html=True)
        if len(mi_equipo) < dps.POKEMON_POR_EQUIPO:
            st.markdown(f'<p class="nota-tabla">Tienes {len(mi_equipo)} de 6 Pokémon: con menos Pokémon aguantas '
                        f'menos tiempo antes de tener que volver a entrar.</p>', unsafe_allow_html=True)
    else:
        st.markdown('<p class="nota-tabla">Elige al menos un Pokémon para ver tus resultados.</p>',
                    unsafe_allow_html=True)

# ---------------------------------------------------------------------------
# Cómo se calcula, datos y limitaciones
# ---------------------------------------------------------------------------
st.markdown('<div id="datos"></div>', unsafe_allow_html=True)

with st.expander("¿Cómo se calcula?"):
    st.markdown(f"""
- **Daño de un ataque** = ⌊0.5 × Poder × (Ataque / Defensa del jefe) × Multiplicadores⌋ + 1.
  Multiplicadores: efectividad de tipo, ×{dps.STAB} si el ataque es del tipo del Pokémon,
  ×{dps.BONO_CLIMA} si el clima lo potencia, ×{dps.BONO_OSCURO_ATAQUE} si es oscuro, y el bono Mega.
- **Megas:** cada jugador solo puede tener 1 Mega activa, así que el equipo lleva como máximo 1.
  Con la Mega en la incursión, todos los ataques del grupo pegan ×{dps.BONO_MEGA_MISMO_TIPO:g} si son de un tipo
  de la Mega y ×{dps.BONO_MEGA_OTRO_TIPO:g} si no (los bonos de varias Megas no se suman). Probamos las
  {dps.MEGAS_A_PROBAR} mejores Megas y un equipo sin Mega, y nos quedamos con el que hace más daño por jugador.
- **DPS**: un ciclo son los ataques rápidos necesarios para llenar la energía + un ataque cargado.
  DPS = daño del ciclo ÷ segundos del ciclo.
- **TDO** = DPS × segundos que aguanta antes de debilitarse. El daño del jefe se promedia entre
  todas sus combinaciones de ataques posibles, con {dps.RETRASO_JEFE:g} s de espera entre ataques.
- **Jugadores mínimos** = vida del jefe ÷ (DPS efectivo de un jugador × tiempo límite).
  Cada jugador lleva el equipo de 6; al caer los 6 pierde {dps.TIEMPO_REINGRESO:g} s en volver a entrar.
- Atacantes con valores individuales perfectos (15/15/15), también en «Mi equipo».
""")

col_datos, col_limites = st.columns(2, gap="medium")
with col_datos:
    with st.container(border=True, key="tarjeta_datos"):
        encabezado("database", "Datos: fuente, fecha y límites")
        st.markdown(f"""
- **Estadísticas, ataques, tipos y clima:** [PoGoAPI](https://pogoapi.net), datos de la
  comunidad obtenidos del juego. Descargados el **{fecha_datos}**.
- **Incursiones vigentes (● en el selector):** [LeekDuck](https://leekduck.com/raid-bosses/); si no
  responde, [Serebii](https://www.serebii.net/pokemongo/raidbattles.shtml) o
  [Pokebase](https://pokebase.app/pokemon-go/raids). Se consultan cada hora.
- **Megaevoluciones que ya salieron (estadísticas y tipos):** [DialgaDex](https://www.dialgadex.com),
  de su base pública [pokemon-resources](https://github.com/mgrann03/pokemon-resources).
- **Vida, multiplicador y tiempo de cada nivel de incursión:** Bulbapedia, *Raid Battle (GO)*.
- **Comparación de resultados:** [base de datos de Pokémon GO Hub](https://db.pokemongohub.net)
  (tablas de mejores contadores).
- Pokémon y Pokémon GO son marcas de The Pokémon Company, Nintendo y Scopely.
  Esta app es un proyecto escolar sin fines de lucro.
""")

with col_limites:
    with st.container(border=True, key="tarjeta_limites"):
        encabezado("report", "Limitaciones")
        st.markdown(f"""
- **No esquivamos ni consideramos el tiempo de animación al entrar.** En la práctica se pierde algo
  de tiempo, así que el número real de jugadores podría ser **uno más** que los {plan['jugadores_minimos']} estimados.
- **Los ataques del jefe son aleatorios** y aquí se promedian. Si al jefe le toca un ataque muy eficaz contra
  {mejor['Atacante']}, ese atacante aguanta menos y conviene uno más resistente (ordenen por TDO).
- **Suponemos que todos llevan los 6 mejores a nivel {nivel_atacantes} y con valores perfectos.** Un grupo con
  Pokémon más débiles necesitará más jugadores: prueben el control de nivel.
- **Los datos de PoGoAPI pueden ir atrasados** frente a la última actualización del juego (ataques
  rebalanceados). Por eso se puede elegir cualquier Pokémon como jefe.
- **Para los jefes oscuros se usan las estadísticas del Pokémon normal**, y las fuentes de
  incursiones vigentes a veces difieren entre sí por unas horas cuando cambia el evento.
- **Suponemos que la Mega está en la incursión todo el tiempo.** En el juego su bono solo cuenta mientras
  está peleando; si se debilita pronto, el grupo pierde parte del bono.
- **No incluimos Dinamax, bonos de amistad ni el estado “enfurecido” de los jefes oscuros.**
""")

st.markdown('<p class="pie">Equipo: ' + " · ".join(INTEGRANTES) +
            " · Big Data · Universidad Marista de Mérida</p>", unsafe_allow_html=True)
