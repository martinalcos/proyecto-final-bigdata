"""
Modelo de DPS para incursiones de Pokémon GO.

Este archivo hace TODOS los cálculos. La app (app.py) solo lo usa y muestra
los resultados. Así, cada cifra de la app se puede verificar corriendo las
mismas funciones desde consultas/verificar_cifras.py.

Glosario:
- DPS: daño por segundo que hace un atacante.
- TDO: daño total que alcanza a hacer un atacante antes de debilitarse.
- Ciclo: varios ataques rápidos hasta juntar energía + un ataque cargado.
"""

import json
import math
from pathlib import Path

import pandas as pd

CARPETA_DATOS = Path(__file__).resolve().parent / "data"

# ---------------------------------------------------------------------------
# Constantes del juego y supuestos del modelo
# ---------------------------------------------------------------------------

IV = 15                      # Suponemos atacantes con valores individuales perfectos (15/15/15)
STAB = 1.2                   # Bono si el ataque es del mismo tipo que el Pokémon
BONO_CLIMA = 1.2             # Bono si el clima potencia el tipo del ataque
BONO_OSCURO_ATAQUE = 1.2     # Los Pokémon oscuros pegan 20% más...
BONO_OSCURO_DEFENSA = 0.8333 # ...pero reciben más daño (defensa x 5/6)

# Segundos que el jefe espera entre sus ataques rápidos (supuesto: la
# comunidad estima entre 1.5 y 2.5 s; usamos 2 s).
RETRASO_JEFE = 2.0
# Segundos que se pierden cuando caen tus 6 Pokémon y vuelves a entrar (supuesto).
TIEMPO_REINGRESO = 15.0
POKEMON_POR_EQUIPO = 6

# Vida fija, multiplicador de ataque/defensa y tiempo límite de cada nivel de
# incursión. Fuente: Bulbapedia, "Raid Battle (GO)".
NIVELES_INCURSION = {
    "1 estrella": {"vida": 600, "multiplicador": 0.5974, "tiempo": 180},
    "3 estrellas": {"vida": 3600, "multiplicador": 0.73, "tiempo": 180},
    "Mega": {"vida": 9000, "multiplicador": 0.79, "tiempo": 300},
    "5 estrellas (legendaria)": {"vida": 15000, "multiplicador": 0.79, "tiempo": 300},
    "Élite": {"vida": 20000, "multiplicador": 0.79, "tiempo": 300},
    "Mega legendaria / Primigenia": {"vida": 22500, "multiplicador": 0.79, "tiempo": 300},
}

# Cómo nombra PoGoAPI cada nivel -> nuestro nombre
NIVEL_API = {
    "1": "1 estrella",
    "2": "1 estrella",
    "3": "3 estrellas",
    "4": "3 estrellas",
    "5": "5 estrellas (legendaria)",
    "ex": "5 estrellas (legendaria)",
    "6": "Mega legendaria / Primigenia",
    "mega": "Mega",
    "mega_legendary": "Mega legendaria / Primigenia",
}

# PoGoAPI solo trae multiplicadores hasta el nivel 45. Estos son los de los
# niveles 46 a 51 (fuente: Bulbapedia, tabla de multiplicadores de CP).
MULTIPLICADORES_EXTRA = {
    46: 0.82029999, 47: 0.82529999, 48: 0.83029999,
    49: 0.83529999, 50: 0.84029999, 51: 0.84529999,
}

CLIMAS = {
    "Sin clima que potencie": None,
    "Soleado": "Clear",
    "Lluvioso": "Rainy",
    "Parcialmente nublado": "Partly Cloudy",
    "Nublado": "Overcast",
    "Viento": "Windy",
    "Nieve": "Snow",
    "Niebla": "Fog",
}

TIPOS_ES = {
    "Normal": "Normal", "Fighting": "Lucha", "Flying": "Volador", "Poison": "Veneno",
    "Ground": "Tierra", "Rock": "Roca", "Bug": "Bicho", "Ghost": "Fantasma",
    "Steel": "Acero", "Fire": "Fuego", "Water": "Agua", "Grass": "Planta",
    "Electric": "Eléctrico", "Psychic": "Psíquico", "Ice": "Hielo", "Dragon": "Dragón",
    "Dark": "Siniestro", "Fairy": "Hada",
}


# ---------------------------------------------------------------------------
# 1. Cargar los datos descargados de PoGoAPI
# ---------------------------------------------------------------------------

def cargar_json(nombre):
    with open(CARPETA_DATOS / f"{nombre}.json", encoding="utf-8") as archivo:
        return json.load(archivo)


def _ids_de(datos):
    """released_pokemon y shadow_pokemon pueden venir como dict o lista: sacamos los ids."""
    if isinstance(datos, dict):
        if all(str(k).isdigit() for k in datos):
            return {int(k) for k in datos}
        datos = list(datos.values())
    return {int(v["id"]) if isinstance(v, dict) else int(v) for v in datos}


def cargar_datos():
    """Lee los JSON de data/ y los junta en tablas fáciles de usar."""
    stats = pd.DataFrame(cargar_json("pokemon_stats"))
    tipos = pd.DataFrame(cargar_json("pokemon_types"))[["pokemon_id", "form", "type"]]
    movs = pd.DataFrame(cargar_json("current_pokemon_moves"))[
        ["pokemon_id", "form", "fast_moves", "charged_moves",
         "elite_fast_moves", "elite_charged_moves"]
    ]

    pokemon = stats.merge(tipos, on=["pokemon_id", "form"]).merge(movs, on=["pokemon_id", "form"])

    # Solo Pokémon que ya salieron en el juego
    liberados = _ids_de(cargar_json("released_pokemon"))
    pokemon = pokemon[pokemon["pokemon_id"].isin(liberados)]

    # Muchas formas son disfraces con las mismas estadísticas que la normal:
    # dejamos una sola fila por combinación de estadísticas y tipos.
    pokemon = pokemon.assign(
        _normal=(pokemon["form"] != "Normal"),
        _tipos=pokemon["type"].apply(tuple),
    ).sort_values(["pokemon_id", "_normal"])
    pokemon = pokemon.drop_duplicates(
        subset=["pokemon_id", "base_attack", "base_defense", "base_stamina", "_tipos"]
    ).drop(columns=["_normal", "_tipos"])

    pokemon["nombre"] = pokemon.apply(
        lambda f: f["pokemon_name"] if f["form"] == "Normal"
        else f"{f['pokemon_name']} ({f['form']})",
        axis=1,
    )

    rapidos = {m["name"]: m for m in cargar_json("fast_moves")}
    cargados = {m["name"]: m for m in cargar_json("charged_moves")}

    multiplicadores = {float(f["level"]): f["multiplier"] for f in cargar_json("cp_multiplier")}
    multiplicadores.update({float(k): v for k, v in MULTIPLICADORES_EXTRA.items()})

    # Jefes actuales según PoGoAPI (solo los que encontramos en la tabla de Pokémon).
    # Ojo: para los jefes Mega se usan las estadísticas del Pokémon sin megaevolucionar.
    nombres_validos = set(pokemon["nombre"])
    jefes = []
    for clave, lista in cargar_json("raid_bosses")["current"].items():
        for jefe in lista:
            nombre = jefe["name"] if jefe.get("form", "Normal") == "Normal" \
                else f"{jefe['name']} ({jefe['form']})"
            if nombre in nombres_validos:
                jefes.append({"nombre": nombre,
                              "nivel": NIVEL_API.get(str(clave), "5 estrellas (legendaria)")})

    return {
        "pokemon": pokemon.reset_index(drop=True),
        "rapidos": rapidos,
        "cargados": cargados,
        "efectividad": cargar_json("type_effectiveness"),
        "clima": cargar_json("weather_boosts"),
        "multiplicadores": multiplicadores,
        "oscuros": _ids_de(cargar_json("shadow_pokemon")),
        "jefes_actuales": jefes,
    }


# ---------------------------------------------------------------------------
# 2. Fórmulas
# ---------------------------------------------------------------------------

def efectividad(tipo_ataque, tipos_defensor, tabla):
    """Multiplica la efectividad contra cada tipo del defensor (1.6, 0.625, 0.390625...)."""
    total = 1.0
    for tipo in tipos_defensor:
        total *= tabla[tipo_ataque][tipo]
    return total


def danio(poder, ataque, defensa, multiplicador):
    """Fórmula de daño de Pokémon GO: floor(0.5 * Poder * Ataque/Defensa * Multiplicadores) + 1."""
    return math.floor(0.5 * poder * (ataque / defensa) * multiplicador) + 1


def multiplicador_ataque(movimiento, tipos_usuario, tipos_rival, clima, datos, oscuro=False):
    m = efectividad(movimiento["type"], tipos_rival, datos["efectividad"])
    if movimiento["type"] in tipos_usuario:
        m *= STAB
    if clima and movimiento["type"] in datos["clima"].get(clima, []):
        m *= BONO_CLIMA
    if oscuro:
        m *= BONO_OSCURO_ATAQUE
    return m


def dps_ciclo(danio_rapido, seg_rapido, energia_rapido, danio_cargado, seg_cargado, costo_cargado):
    """
    Un ciclo = n ataques rápidos (hasta juntar la energía del cargado) + 1 ataque cargado.
    DPS = daño del ciclo / duración del ciclo.
    Si usar el cargado no conviene, se queda con solo ataques rápidos.
    """
    if seg_rapido <= 0:
        return 0.0
    solo_rapido = danio_rapido / seg_rapido
    if energia_rapido <= 0 or costo_cargado <= 0:
        return solo_rapido
    n = math.ceil(costo_cargado / energia_rapido)
    danio_total = n * danio_rapido + danio_cargado
    tiempo_total = n * seg_rapido + seg_cargado
    return max(danio_total / tiempo_total, solo_rapido)


def estadisticas_atacante(fila, nivel, datos, oscuro=False):
    cpm = datos["multiplicadores"][float(nivel)]
    ataque = (fila["base_attack"] + IV) * cpm
    defensa = (fila["base_defense"] + IV) * cpm
    if oscuro:
        defensa *= BONO_OSCURO_DEFENSA
    vida = math.floor((fila["base_stamina"] + IV) * cpm)
    return ataque, defensa, vida


def estadisticas_jefe(fila, nivel_incursion):
    info = NIVELES_INCURSION[nivel_incursion]
    ataque = (fila["base_attack"] + IV) * info["multiplicador"]
    defensa = (fila["base_defense"] + IV) * info["multiplicador"]
    return ataque, defensa, info["vida"]


def dps_del_jefe(jefe, ataque_jefe, defensa_atacante, tipos_atacante, clima, datos):
    """
    Daño por segundo que el jefe le hace a UN atacante. Como no sabemos qué
    ataques le tocaron al jefe, promediamos todas sus combinaciones posibles.
    El jefe espera RETRASO_JEFE segundos extra entre ataques rápidos.
    """
    resultados = []
    for nombre_r in jefe["fast_moves"]:
        for nombre_c in jefe["charged_moves"]:
            r = datos["rapidos"].get(nombre_r)
            c = datos["cargados"].get(nombre_c)
            if r is None or c is None:
                continue
            d_r = danio(r["power"], ataque_jefe, defensa_atacante,
                        multiplicador_ataque(r, jefe["type"], tipos_atacante, clima, datos))
            d_c = danio(c["power"], ataque_jefe, defensa_atacante,
                        multiplicador_ataque(c, jefe["type"], tipos_atacante, clima, datos))
            resultados.append(dps_ciclo(
                d_r, r["duration"] / 1000 + RETRASO_JEFE, r["energy_delta"],
                d_c, c["duration"] / 1000 + RETRASO_JEFE, abs(c["energy_delta"]),
            ))
    if not resultados:
        # Sin datos de ataques del jefe: usamos un ataque neutro genérico (poder 12, 1 s)
        return danio(12, ataque_jefe, defensa_atacante, 1.0) / (1 + RETRASO_JEFE)
    return sum(resultados) / len(resultados)


# ---------------------------------------------------------------------------
# 3. Simulación: todos los atacantes contra un jefe
# ---------------------------------------------------------------------------

def buscar_pokemon(nombre, datos):
    tabla = datos["pokemon"]
    encontrado = tabla[tabla["nombre"] == nombre]
    if encontrado.empty:
        raise ValueError(f"No encontré a {nombre} en los datos")
    return encontrado.iloc[0]


def simular(nombre_jefe, nivel_incursion, clima, nivel_atacantes, datos,
            incluir_oscuros=True, incluir_elite=False):
    """Calcula DPS y TDO de cada atacante y cada combinación de ataques contra el jefe."""
    jefe = buscar_pokemon(nombre_jefe, datos)
    ataque_jefe, defensa_jefe, _ = estadisticas_jefe(jefe, nivel_incursion)

    filas = []
    for _, poke in datos["pokemon"].iterrows():
        variantes = [False]
        if incluir_oscuros and poke["pokemon_id"] in datos["oscuros"] and poke["form"] == "Normal":
            variantes.append(True)

        rapidos = list(poke["fast_moves"]) + (list(poke["elite_fast_moves"]) if incluir_elite else [])
        cargados = list(poke["charged_moves"]) + (list(poke["elite_charged_moves"]) if incluir_elite else [])

        for oscuro in variantes:
            ataque, defensa, vida = estadisticas_atacante(poke, nivel_atacantes, datos, oscuro)
            dps_recibido = dps_del_jefe(jefe, ataque_jefe, defensa, poke["type"], clima, datos)
            segundos_en_pie = vida / dps_recibido

            for nombre_r in rapidos:
                r = datos["rapidos"].get(nombre_r)
                if r is None:
                    continue
                d_r = danio(r["power"], ataque, defensa_jefe,
                            multiplicador_ataque(r, poke["type"], jefe["type"], clima, datos, oscuro))
                for nombre_c in cargados:
                    c = datos["cargados"].get(nombre_c)
                    if c is None:
                        continue
                    d_c = danio(c["power"], ataque, defensa_jefe,
                                multiplicador_ataque(c, poke["type"], jefe["type"], clima, datos, oscuro))
                    dps = dps_ciclo(d_r, r["duration"] / 1000, r["energy_delta"],
                                    d_c, c["duration"] / 1000, abs(c["energy_delta"]))
                    tdo = dps * segundos_en_pie
                    filas.append({
                        "Atacante": ("Oscuro " if oscuro else "") + poke["nombre"],
                        "Tipos": " / ".join(TIPOS_ES.get(t, t) for t in poke["type"]),
                        "Ataque rápido": nombre_r,
                        "Ataque cargado": nombre_c,
                        "Élite": nombre_r in poke["elite_fast_moves"] or nombre_c in poke["elite_charged_moves"],
                        "DPS": dps,
                        "TDO": tdo,
                        "Equilibrio": (dps ** 3 * tdo) ** 0.25,
                        "Segundos en pie": segundos_en_pie,
                    })
    return pd.DataFrame(filas)


def mejores(resultados, criterio="Equilibrio", cuantos=20):
    """Deja la mejor combinación de ataques de cada atacante y ordena por el criterio."""
    mejor_de_cada_uno = (resultados.sort_values(criterio, ascending=False)
                         .drop_duplicates("Atacante"))
    return mejor_de_cada_uno.head(cuantos).reset_index(drop=True)


# ---------------------------------------------------------------------------
# 4. ¿Cuántos jugadores hacen falta?
# ---------------------------------------------------------------------------

def plan_de_incursion(equipo, nivel_incursion, jugadores):
    """
    Supone que cada jugador lleva el mismo equipo de 6 (los 6 mejores).
    Cuando caen los 6, pierde TIEMPO_REINGRESO segundos y vuelve a entrar.
    """
    info = NIVELES_INCURSION[nivel_incursion]
    seis = equipo.head(POKEMON_POR_EQUIPO)
    dps_equipo = seis["DPS"].mean()
    aguante_equipo = seis["Segundos en pie"].sum()  # segundos hasta que caen los 6
    dps_efectivo = dps_equipo * aguante_equipo / (aguante_equipo + TIEMPO_REINGRESO)

    tiempo_para_ganar = info["vida"] / (jugadores * dps_efectivo)
    jugadores_minimos = math.ceil(info["vida"] / (dps_efectivo * info["tiempo"]))
    return {
        "dps_por_jugador": dps_efectivo,
        "tiempo_para_ganar": tiempo_para_ganar,
        "tiempo_limite": info["tiempo"],
        "vida_jefe": info["vida"],
        "jugadores_minimos": jugadores_minimos,
        "alcanza": tiempo_para_ganar <= info["tiempo"],
    }


# ---------------------------------------------------------------------------
# 5. Mi equipo: los Pokémon del jugador, con sus niveles y ataques
# ---------------------------------------------------------------------------

def evaluar_pokemon(nombre, nivel, nombre_rapido, nombre_cargado, oscuro,
                    nombre_jefe, nivel_incursion, clima, datos):
    """DPS y TDO de UN Pokémon del jugador, con su nivel y los ataques que eligió."""
    jefe = buscar_pokemon(nombre_jefe, datos)
    ataque_jefe, defensa_jefe, _ = estadisticas_jefe(jefe, nivel_incursion)
    poke = buscar_pokemon(nombre, datos)

    ataque, defensa, vida = estadisticas_atacante(poke, nivel, datos, oscuro)
    segundos_en_pie = vida / dps_del_jefe(jefe, ataque_jefe, defensa, poke["type"], clima, datos)

    r = datos["rapidos"][nombre_rapido]
    c = datos["cargados"][nombre_cargado]
    d_r = danio(r["power"], ataque, defensa_jefe,
                multiplicador_ataque(r, poke["type"], jefe["type"], clima, datos, oscuro))
    d_c = danio(c["power"], ataque, defensa_jefe,
                multiplicador_ataque(c, poke["type"], jefe["type"], clima, datos, oscuro))
    dps = dps_ciclo(d_r, r["duration"] / 1000, r["energy_delta"],
                    d_c, c["duration"] / 1000, abs(c["energy_delta"]))
    tdo = dps * segundos_en_pie
    return {
        "Atacante": ("Oscuro " if oscuro else "") + nombre,
        "Nivel": nivel,
        "Tipos": " / ".join(TIPOS_ES.get(t, t) for t in poke["type"]),
        "Ataque rápido": nombre_rapido,
        "Ataque cargado": nombre_cargado,
        "DPS": dps,
        "TDO": tdo,
        "Equilibrio": (dps ** 3 * tdo) ** 0.25,
        "Segundos en pie": segundos_en_pie,
    }


# ---------------------------------------------------------------------------
# 6. Qué tipos de ataque le pegan fuerte (o débil) al jefe
# ---------------------------------------------------------------------------

def tipos_contra_jefe(nombre_jefe, clima, datos):
    """Lista de (tipo en español, multiplicador, ¿lo potencia el clima?) de más a menos eficaz."""
    jefe = buscar_pokemon(nombre_jefe, datos)
    potenciados = datos["clima"].get(clima, []) if clima else []
    lista = [(TIPOS_ES.get(t, t), efectividad(t, jefe["type"], datos["efectividad"]), t in potenciados)
             for t in datos["efectividad"]]
    return sorted(lista, key=lambda x: -x[1])
