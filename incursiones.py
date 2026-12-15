"""
Jefes de incursión vigentes.

PoGoAPI tiene estadísticas y ataques confiables, pero su lista de jefes
"actuales" lleva años sin actualizarse. Por eso las incursiones vigentes se
consultan en fuentes complementarias, en este orden:

1. LeekDuck (https://leekduck.com/raid-bosses/): se actualiza el mismo día de
   cada rotación y distingue formas regionales (p. ej. Braviary de Hisui).
2. Serebii (https://www.serebii.net/pokemongo/raidbattles.shtml)
3. Pokebase (https://pokebase.app/pokemon-go/raids): a veces tarda en cambiar.
4. La última lista que sí se pudo descargar (data/jefes_vigentes.json)

Si ninguna funciona, la app usa la lista de PoGoAPI.
"""

import html
import json
import re
from datetime import date
from pathlib import Path

import requests

URL_LEEKDUCK = "https://leekduck.com/raid-bosses/"
URL_POKEBASE = "https://pokebase.app/pokemon-go/raids"
URL_SEREBII = "https://www.serebii.net/pokemongo/raidbattles.shtml"
CABECERAS = {"User-Agent": "Mozilla/5.0 (proyecto escolar DPS Raid Planner)"}
ARCHIVO_RESPALDO = Path(__file__).resolve().parent / "data" / "jefes_vigentes.json"

# Palabras de las fuentes -> cómo las escribe PoGoAPI en la forma
FORMAS = {"alolan": "alola", "paldean": "paldea"}


# ---------------------------------------------------------------------------
# Nivel de la incursión a partir del nombre de la sección
# ---------------------------------------------------------------------------

def _nivel(seccion):
    """Convierte 'tier-5', 'mega', '☆☆☆ List', 'Shadow ☆ List'... en nuestro nivel."""
    s = seccion.lower()
    if "elite" in s:  # las Élite ya no salen en la app: cuentan como legendarias de 5 estrellas
        return "5 estrellas (legendaria)"
    if "primal" in s or ("mega" in s and "legendary" in s) or "super mega" in s:
        return "Mega legendaria / Primigenia"
    if "mega" in s:
        return "Mega"
    numero = re.search(r"tier-(\d)", s)
    estrellas = int(numero.group(1)) if numero else s.count("☆")
    if estrellas >= 6:
        return "Mega legendaria / Primigenia"
    if estrellas == 5:
        return "5 estrellas (legendaria)"
    if estrellas >= 3:
        return "3 estrellas"
    if estrellas >= 1:
        return "1 estrella"
    return None  # sección que no es de incursiones (Max Battles, próximos, etc.)


# ---------------------------------------------------------------------------
# Emparejar el nombre de la fuente con un nombre de nuestra tabla
# ---------------------------------------------------------------------------

def _clave(texto):
    return re.sub(r"[^a-z0-9]", "", texto.lower())


def _emparejar(nombre_fuente, nombres_validos):
    """'Shadow Dialga' -> 'Dialga', 'mega-gengar' -> 'Mega Gengar', 'Alolan Marowak' -> 'Marowak (Alola)'."""
    por_clave = {_clave(n): n for n in nombres_validos}
    partes = [FORMAS.get(p, p) for p in re.split(r"[\s\-()]+", nombre_fuente.lower()) if p]
    oscuro = bool(partes) and partes[0] == "shadow"
    if oscuro:
        partes = partes[1:]
    # Primero con 'Mega'/'Primal' (las Megas tienen sus propias estadísticas)
    for intento in (partes, [p for p in partes if p not in ("mega", "primal")]):
        encontrado = _buscar(intento, por_clave)
        if encontrado:
            return encontrado, oscuro
    return None, oscuro


def _buscar(partes, por_clave):
    # Probar 'marowak alola' y 'alola marowak', y luego quitar palabras del final
    # (p. ej. 'charizard x' -> 'charizard').
    for fin in range(len(partes), 0, -1):
        trozo = partes[:fin]
        for orden in (trozo, trozo[1:] + trozo[:1]):
            encontrado = por_clave.get(_clave("".join(orden)))
            if encontrado:
                return encontrado
            # Formas con apellido en PoGoAPI ('Darmanitan (Galarian_standard)')
            parecidos = sorted((k for k in por_clave if k.startswith(_clave("".join(orden)))),
                               key=lambda k: ("standard" not in k, len(k)))
            if len(trozo) > 1 and parecidos:
                return por_clave[parecidos[0]]
    return None


# ---------------------------------------------------------------------------
# Lectores de cada fuente: regresan [(nombre en la fuente, sección), ...]
# ---------------------------------------------------------------------------

def _descargar(url):
    respuesta = requests.get(url, headers=CABECERAS, timeout=20)
    respuesta.raise_for_status()
    return respuesta.text


def _leer_leekduck():
    pagina = _descargar(URL_LEEKDUCK)
    inicio = pagina.find('class="raid-bosses"')
    if inicio < 0:
        raise ValueError("LeekDuck cambió su página")
    jefes, seccion, oscuras = [], None, False
    patron = r'<h2>([^<]+)</h2>|<h2 class="header[^"]*" data-tier="([^"]+)"|<p class="name[^"]*">([^<]+)</p>'
    for m in re.finditer(patron, pagina[inicio:]):
        titulo, nivel, nombre = m.groups()
        if titulo:
            if "shadow" not in titulo.lower():
                break  # después de las incursiones oscuras ya no hay jefes
            oscuras = True
        elif nivel:
            nivel = nivel.strip().lower().replace(" ", "-")
            seccion = ("shadow-" if oscuras else "") + (f"tier-{nivel}" if nivel.isdigit() else nivel)
        elif nombre and seccion:
            jefes.append((html.unescape(nombre.strip()), seccion))
    return jefes


def _leer_pokebase():
    pagina = _descargar(URL_POKEBASE)
    secciones = list(re.finditer(r'id="((?:shadow-)?tier-\d|mega[a-z-]*|elite[a-z-]*|primal[a-z-]*|up-next)"', pagina))
    jefes = []
    for i, seccion in enumerate(secciones):
        nombre_seccion = seccion.group(1)
        if nombre_seccion == "up-next":
            break  # lo que viene después son incursiones futuras
        fin = secciones[i + 1].start() if i + 1 < len(secciones) else len(pagina)
        vistos = set()
        for enlace in re.finditer(r'href="/pokemon-go/pokemon/([a-z0-9-]+)"', pagina[seccion.start():fin]):
            if enlace.group(1) not in vistos:
                vistos.add(enlace.group(1))
                jefes.append((enlace.group(1), nombre_seccion))
    return jefes


def _leer_serebii():
    pagina = _descargar(URL_SEREBII)
    pagina = pagina[pagina.find("Current Raid Boss List"):]
    pagina = re.sub(r"<script.*?</script>|<style.*?</style>", "", pagina, flags=re.S)
    lineas = [l.strip() for l in html.unescape(re.sub(r"<[^>]+>", "\n", pagina)).splitlines() if l.strip()]
    jefes, seccion = [], None
    for i, linea in enumerate(lineas):
        if linea == "Pokémon Listings":
            break
        if linea.endswith("List") and linea != "Current Raid Boss List":
            seccion = linea
        elif seccion and re.fullmatch(r"#\d{3,4}", linea) and i + 1 < len(lineas):
            prefijo = "Shadow " if seccion.startswith("Shadow") else ""
            jefes.append((prefijo + lineas[i + 1], seccion))
    return jefes


FUENTES = [
    ("LeekDuck", URL_LEEKDUCK, _leer_leekduck),
    ("Serebii", URL_SEREBII, _leer_serebii),
    ("Pokebase", URL_POKEBASE, _leer_pokebase),
]


# ---------------------------------------------------------------------------
# Función principal
# ---------------------------------------------------------------------------

def _convertir(crudos, nombres_validos):
    jefes, vistos = [], set()
    for nombre_fuente, seccion in crudos:
        nivel = _nivel(seccion)
        nombre, oscuro = _emparejar(nombre_fuente, nombres_validos)
        if not nivel or not nombre or (nombre, nivel, oscuro) in vistos:
            continue
        vistos.add((nombre, nivel, oscuro))
        jefes.append({"nombre": nombre, "nivel": nivel, "oscuro": oscuro})
    return jefes


def jefes_vigentes(nombres_validos):
    """
    Regresa {"jefes": [...], "fuente": "LeekDuck", "url": ..., "fecha": "2026-12-14"}
    o None si no hay ninguna lista (ni en internet ni guardada).
    """
    for fuente, url, leer in FUENTES:
        try:
            jefes = _convertir(leer(), nombres_validos)
        except (requests.RequestException, ValueError):
            continue
        if jefes:
            resultado = {"jefes": jefes, "fuente": fuente, "url": url, "fecha": date.today().isoformat()}
            try:
                ARCHIVO_RESPALDO.write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")
            except OSError:
                pass  # p. ej. en un servidor de solo lectura; no es grave
            return resultado

    if ARCHIVO_RESPALDO.exists():
        guardado = json.loads(ARCHIVO_RESPALDO.read_text(encoding="utf-8"))
        guardado["jefes"] = [j for j in guardado["jefes"] if j["nombre"] in nombres_validos]
        guardado["fuente"] += " (copia guardada)"
        return guardado
    return None
