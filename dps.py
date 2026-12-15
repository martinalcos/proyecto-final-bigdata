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

import numpy as np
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
SUFIJO_OSCURO = " oscuro"    # «Moltres oscuro»: primero el nombre, luego «oscuro»

# Megaevoluciones. Cada jugador solo puede tener 1 Mega activa. Mientras está
# en la incursión, TODOS los atacantes pegan más: x1.3 si el ataque es de un
# tipo de la Mega y x1.1 si no. Los bonos de varias Megas no se suman: cada
# ataque recibe el más alto. Las Primigenias potencian tipos extra.
BONO_MEGA_MISMO_TIPO = 1.3
BONO_MEGA_OTRO_TIPO = 1.1
TIPOS_EXTRA_PRIMIGENIA = {
    "Primal Kyogre": ["Electric", "Bug"],
    "Primal Groudon": ["Fire", "Grass"],
}
# Cuántas Megas probamos como «la Mega del equipo» (las mejores según el criterio)
MEGAS_A_PROBAR = 8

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

# Orden del selector: primero «sin clima», después en orden alfabético
CLIMAS = {
    "Sin clima que potencie": None,
    "Lluvioso": "Rainy",
    "Niebla": "Fog",
    "Nieve": "Snow",
    "Nublado": "Overcast",
    "Parcialmente nublado": "Partly Cloudy",
    "Soleado": "Clear",
    "Viento": "Windy",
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


def _filas_mega(pokemon):
    """
    Una fila por cada Mega que ya salió en el juego (data/megas.json, de DialgaDex).
    Usa las estadísticas y tipos de la Mega y los ataques de su forma normal.
    """
    archivo = CARPETA_DATOS / "megas.json"
    if not archivo.exists():
        return pokemon.iloc[0:0]
    normales = pokemon[pokemon["form"] == "Normal"].set_index("pokemon_id")
    filas = []
    for mega in json.loads(archivo.read_text(encoding="utf-8"))["megas"]:
        if not mega["liberada"] or mega["pokemon_id"] not in normales.index:
            continue
        fila = normales.loc[mega["pokemon_id"]].copy()
        fila["pokemon_id"] = mega["pokemon_id"]
        fila["form"] = "Mega"
        fila["nombre"] = mega["nombre"]
        fila["type"] = mega["tipos"]
        for stat in ("base_attack", "base_defense", "base_stamina"):
            fila[stat] = mega[stat]
        fila["mega"] = True
        legendaria = mega["clase"] or mega["nombre"].startswith("Primal")
        fila["nivel_jefe"] = "Mega legendaria / Primigenia" if legendaria else "Mega"
        filas.append(fila)
    return pd.DataFrame(filas).reset_index(drop=True)


def tipos_bono_mega(nombre_mega, datos):
    """Tipos de ataque que la Mega potencia x1.3 (sus tipos y, si es Primigenia, los extra)."""
    if not nombre_mega:
        return None
    mega = buscar_pokemon(nombre_mega, datos)
    return list(mega["type"]) + TIPOS_EXTRA_PRIMIGENIA.get(nombre_mega, [])


def bono_mega(tipo_ataque, tipos_bono):
    """x1.3 si el ataque es de un tipo de la Mega, x1.1 si no, x1 si no hay Mega activa."""
    if tipos_bono is None:
        return 1.0
    return BONO_MEGA_MISMO_TIPO if tipo_ataque in tipos_bono else BONO_MEGA_OTRO_TIPO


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

    pokemon["mega"] = False
    pokemon["nivel_jefe"] = "5 estrellas (legendaria)"
    pokemon = pd.concat([pokemon, _filas_mega(pokemon)], ignore_index=True)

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
            incluir_oscuros=True, incluir_elite=False, incluir_megas=True):
    """Calcula DPS y TDO de cada atacante y cada combinación de ataques contra el jefe."""
    jefe = buscar_pokemon(nombre_jefe, datos)
    ataque_jefe, defensa_jefe, _ = estadisticas_jefe(jefe, nivel_incursion)

    filas = []
    for _, poke in datos["pokemon"].iterrows():
        if poke["mega"] and not incluir_megas:
            continue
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
                d_r_base = 0.5 * r["power"] * (ataque / defensa_jefe) * \
                    multiplicador_ataque(r, poke["type"], jefe["type"], clima, datos, oscuro)
                d_r = math.floor(d_r_base) + 1
                for nombre_c in cargados:
                    c = datos["cargados"].get(nombre_c)
                    if c is None:
                        continue
                    d_c_base = 0.5 * c["power"] * (ataque / defensa_jefe) * \
                        multiplicador_ataque(c, poke["type"], jefe["type"], clima, datos, oscuro)
                    d_c = math.floor(d_c_base) + 1
                    dps = dps_ciclo(d_r, r["duration"] / 1000, r["energy_delta"],
                                    d_c, c["duration"] / 1000, abs(c["energy_delta"]))
                    tdo = dps * segundos_en_pie
                    filas.append({
                        "Atacante": poke["nombre"] + (SUFIJO_OSCURO if oscuro else ""),
                        "Tipos": " / ".join(TIPOS_ES.get(t, t) for t in poke["type"]),
                        "Ataque rápido": nombre_r,
                        "Ataque cargado": nombre_c,
                        "Élite": nombre_r in poke["elite_fast_moves"] or nombre_c in poke["elite_charged_moves"],
                        "DPS": dps,
                        "TDO": tdo,
                        "Equilibrio": (dps ** 3 * tdo) ** 0.25,
                        "Segundos en pie": segundos_en_pie,
                        "Mega": bool(poke["mega"]),
                        # Para recalcular el daño con el bono de una Mega (ver aplicar_bono_mega)
                        "_base_r": d_r_base, "_tipo_r": r["type"], "_seg_r": r["duration"] / 1000,
                        "_energia_r": r["energy_delta"],
                        "_base_c": d_c_base, "_tipo_c": c["type"], "_seg_c": c["duration"] / 1000,
                        "_costo_c": abs(c["energy_delta"]),
                    })
    return pd.DataFrame(filas)


def mejores(resultados, criterio="Equilibrio", cuantos=20):
    """Deja la mejor combinación de ataques de cada atacante y ordena por el criterio."""
    mejor_de_cada_uno = (resultados.sort_values(criterio, ascending=False)
                         .drop_duplicates("Atacante"))
    return mejor_de_cada_uno.head(cuantos).reset_index(drop=True)


def aplicar_bono_mega(resultados, tipos_bono):
    """Recalcula DPS, TDO y Equilibrio como si hubiera una Mega activa que potencia `tipos_bono`."""
    tabla = resultados.copy()
    if tipos_bono is None or tabla.empty:
        return tabla
    potencia = lambda tipos: tipos.isin(tipos_bono).map({True: BONO_MEGA_MISMO_TIPO, False: BONO_MEGA_OTRO_TIPO})
    d_r = np.floor(tabla["_base_r"] * potencia(tabla["_tipo_r"])) + 1
    d_c = np.floor(tabla["_base_c"] * potencia(tabla["_tipo_c"])) + 1
    # Mismo ciclo que dps_ciclo, pero para toda la tabla a la vez
    solo_rapido = np.where(tabla["_seg_r"] > 0, d_r / tabla["_seg_r"].where(tabla["_seg_r"] > 0, 1), 0.0)
    puede_cargar = (tabla["_energia_r"] > 0) & (tabla["_costo_c"] > 0)
    n = np.ceil(tabla["_costo_c"] / tabla["_energia_r"].where(tabla["_energia_r"] > 0, 1))
    con_cargado = (n * d_r + d_c) / (n * tabla["_seg_r"] + tabla["_seg_c"])
    tabla["DPS"] = np.where(puede_cargar, np.maximum(con_cargado, solo_rapido), solo_rapido)
    tabla["TDO"] = tabla["DPS"] * tabla["Segundos en pie"]
    tabla["Equilibrio"] = (tabla["DPS"] ** 3 * tabla["TDO"]) ** 0.25
    return tabla


def equipo_recomendado(resultados, criterio, nivel_incursion, datos, cuantos=20):
    """
    Arma el equipo de 6 con MÁXIMO 1 Mega (solo se puede tener 1 activa por jugador).

    Prueba las mejores Megas: con cada una aplica su bono a todos y completa el equipo
    con los 5 mejores atacantes normales. También prueba un equipo sin Mega. Se queda
    con el que hace más daño por jugador (menos jugadores necesarios).

    Regresa (tabla, nombre de la Mega o None). Los primeros 6 de la tabla son el equipo;
    los demás son alternativas normales, ya con el bono de esa Mega.
    """
    normales = resultados[~resultados["Mega"]]
    megas = resultados[resultados["Mega"]]

    opciones = [(mejores(normales, criterio, cuantos), None)]
    if not megas.empty:
        # Cada Mega con su propio bono, para elegir cuáles probar
        con_su_bono = pd.concat(
            aplicar_bono_mega(filas, tipos_bono_mega(nombre, datos))
            for nombre, filas in megas.groupby("Atacante")
        )
        for _, mega in mejores(con_su_bono, criterio, MEGAS_A_PROBAR).iterrows():
            tipos_bono = tipos_bono_mega(mega["Atacante"], datos)
            resto = mejores(aplicar_bono_mega(normales, tipos_bono), criterio, cuantos - 1)
            n = POKEMON_POR_EQUIPO - 1
            equipo = pd.concat([mega.to_frame().T, resto.head(n)]).sort_values(criterio, ascending=False)
            tabla = pd.concat([equipo, resto.iloc[n:]]).reset_index(drop=True)
            tabla[["DPS", "TDO", "Equilibrio", "Segundos en pie"]] = \
                tabla[["DPS", "TDO", "Equilibrio", "Segundos en pie"]].astype(float)
            opciones.append((tabla, mega["Atacante"]))

    return max(opciones, key=lambda o: plan_de_incursion(o[0], nivel_incursion, 1)["dps_por_jugador"])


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
                    nombre_jefe, nivel_incursion, clima, datos, tipos_bono=None):
    """
    DPS y TDO de UN Pokémon del jugador, con su nivel y los ataques que eligió.
    tipos_bono: tipos que potencia la Mega del equipo (None si no lleva Mega).
    """
    jefe = buscar_pokemon(nombre_jefe, datos)
    ataque_jefe, defensa_jefe, _ = estadisticas_jefe(jefe, nivel_incursion)
    poke = buscar_pokemon(nombre, datos)

    ataque, defensa, vida = estadisticas_atacante(poke, nivel, datos, oscuro)
    segundos_en_pie = vida / dps_del_jefe(jefe, ataque_jefe, defensa, poke["type"], clima, datos)

    r = datos["rapidos"][nombre_rapido]
    c = datos["cargados"][nombre_cargado]
    d_r = danio(r["power"], ataque, defensa_jefe,
                multiplicador_ataque(r, poke["type"], jefe["type"], clima, datos, oscuro)
                * bono_mega(r["type"], tipos_bono))
    d_c = danio(c["power"], ataque, defensa_jefe,
                multiplicador_ataque(c, poke["type"], jefe["type"], clima, datos, oscuro)
                * bono_mega(c["type"], tipos_bono))
    dps = dps_ciclo(d_r, r["duration"] / 1000, r["energy_delta"],
                    d_c, c["duration"] / 1000, abs(c["energy_delta"]))
    tdo = dps * segundos_en_pie
    return {
        "Mega": bool(poke["mega"]),
        "Atacante": nombre + (SUFIJO_OSCURO if oscuro else ""),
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
    """Lista de (tipo en español, multiplicador, ¿lo potencia el clima?): de más a menos eficaz y,
    con el mismo multiplicador, en orden alfabético."""
    jefe = buscar_pokemon(nombre_jefe, datos)
    potenciados = datos["clima"].get(clima, []) if clima else []
    lista = [(TIPOS_ES.get(t, t), efectividad(t, jefe["type"], datos["efectividad"]), t in potenciados)
             for t in datos["efectividad"]]
    return sorted(lista, key=lambda x: (-x[1], x[0]))
