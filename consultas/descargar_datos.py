"""
Descarga los datos de PoGoAPI (https://pogoapi.net) a la carpeta data/.

Se corre UNA vez (o cuando quieran actualizar los datos):
    python consultas/descargar_datos.py

Guarda la fecha de descarga en data/FECHA.txt para mostrarla en la app.
"""

from datetime import datetime
from pathlib import Path

import requests

URL_BASE = "https://pogoapi.net/api/v1/"
ARCHIVOS = [
    "pokemon_stats",          # ataque, defensa y resistencia base
    "pokemon_types",          # tipos de cada Pokémon
    "current_pokemon_moves",  # ataques que puede aprender cada Pokémon
    "fast_moves",             # ataques rápidos (poder, energía, duración)
    "charged_moves",          # ataques cargados (poder, costo de energía, duración)
    "type_effectiveness",     # tabla de efectividad de tipos
    "weather_boosts",         # qué tipos potencia cada clima
    "cp_multiplier",          # multiplicador por nivel
    "raid_bosses",            # jefes de incursión
    "shadow_pokemon",         # Pokémon que existen en versión oscura
    "released_pokemon",       # Pokémon que ya salieron en el juego
]

carpeta = Path(__file__).resolve().parent.parent / "data"
carpeta.mkdir(exist_ok=True)

for nombre in ARCHIVOS:
    respuesta = requests.get(URL_BASE + nombre + ".json", timeout=60)
    respuesta.raise_for_status()  # si falla, se detiene con un error claro
    (carpeta / f"{nombre}.json").write_bytes(respuesta.content)
    print(f"OK  {nombre}.json  ({len(respuesta.content) / 1024:.0f} KB)")

fecha = datetime.now().strftime("%Y-%m-%d")
(carpeta / "FECHA.txt").write_text(fecha, encoding="utf-8")
print(f"\nListo. Datos descargados el {fecha}.")
