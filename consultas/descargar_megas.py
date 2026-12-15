"""
Descarga las Megaevoluciones y Regresiones Primigenias a data/megas.json.

PoGoAPI tiene una lista de Megas atrasada (le faltan, por ejemplo, Mega Mewtwo X/Y).
Por eso se usan los datos de DialgaDex (https://www.dialgadex.com), que publica su
base en https://github.com/mgrann03/pokemon-resources. Se guardan solo las Megas,
con sus estadísticas, tipos y si ya salieron en el juego ("released").

Se corre cuando quieran actualizar las Megas:
    python consultas/descargar_megas.py
"""

import json
from datetime import datetime
from pathlib import Path

import requests

URL = "https://raw.githubusercontent.com/mgrann03/pokemon-resources/main/pogo_pkm.min.json"

carpeta = Path(__file__).resolve().parent.parent / "data"
respuesta = requests.get(URL, timeout=60)
respuesta.raise_for_status()

megas = [
    {
        "pokemon_id": p["id"],
        "nombre": p["name"],
        "tipos": p["types"],
        "base_attack": p["stats"]["baseAttack"],
        "base_defense": p["stats"]["baseDefense"],
        "base_stamina": p["stats"]["baseStamina"],
        "clase": p.get("class"),          # Legendary / Mythical / None
        "liberada": bool(p.get("released")),
    }
    for p in respuesta.json()
    if p.get("form", "").startswith("Mega") and p["name"].startswith(("Mega ", "Primal "))
]

archivo = carpeta / "megas.json"
archivo.write_text(json.dumps({"fecha": datetime.now().strftime("%Y-%m-%d"), "fuente": URL, "megas": megas},
                              ensure_ascii=False, indent=1), encoding="utf-8")
print(f"OK  {len(megas)} Megas ({sum(m['liberada'] for m in megas)} ya en el juego) -> {archivo}")
