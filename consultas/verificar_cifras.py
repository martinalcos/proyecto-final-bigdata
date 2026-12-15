"""
Consulta para verificar las cifras que muestra la app.

Ejemplo (desde la carpeta del proyecto):
    python consultas/verificar_cifras.py "Heatran" "5 estrellas (legendaria)" Soleado 40 4

Argumentos: jefe, nivel de incursión, clima, nivel de los atacantes, jugadores.
Imprime los 10 mejores contadores y cuántos jugadores hacen falta, con los
mismos cálculos que usa la app (archivo dps.py).
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import dps  # noqa: E402

jefe = sys.argv[1] if len(sys.argv) > 1 else "Heatran"
nivel_incursion = sys.argv[2] if len(sys.argv) > 2 else "5 estrellas (legendaria)"
clima_es = sys.argv[3] if len(sys.argv) > 3 else "Sin clima que potencie"
nivel = float(sys.argv[4]) if len(sys.argv) > 4 else 40
jugadores = int(sys.argv[5]) if len(sys.argv) > 5 else 4

datos = dps.cargar_datos()
resultados = dps.simular(jefe, nivel_incursion, dps.CLIMAS[clima_es], nivel, datos)
top, mega = dps.equipo_recomendado(resultados, "Equilibrio", nivel_incursion, datos, 10)
plan = dps.plan_de_incursion(top, nivel_incursion, jugadores)

print(f"Jefe: {jefe} | {nivel_incursion} | clima: {clima_es} | atacantes nivel {nivel:g}\n")
print(top[["Atacante", "Ataque rápido", "Ataque cargado", "DPS", "TDO", "Equilibrio"]]
      .round(1).to_string(index=False))
print(f"\nMega del equipo (máximo 1 por jugador): {mega or 'ninguna'}")
print(f"\nVida del jefe: {plan['vida_jefe']}")
print(f"DPS efectivo por jugador (equipo de 6): {plan['dps_por_jugador']:.1f}")
print(f"Tiempo para ganar con {jugadores} jugadores: {plan['tiempo_para_ganar']:.0f} s "
      f"(límite {plan['tiempo_limite']} s)")
print(f"Jugadores mínimos estimados: {plan['jugadores_minimos']}")
