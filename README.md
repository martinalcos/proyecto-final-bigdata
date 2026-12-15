# ¿Qué Pokémon llevar a la incursión y cuántos jugadores hacen falta?

Proyecto final de Big Data · Universidad Marista de Mérida

**Integrantes:** Martin Alcocer · Melissa Díaz

## La pregunta de decisión

- **Qué se decide:** qué Pokémon y qué ataques llevar contra un jefe de incursión, y cuántos jugadores hacen falta.
- **Para quién:** grupos pequeños de jugadores que no siempre juntan 5 o 6 personas.
- **Criterio:** ganar dentro del tiempo límite con el menor número de jugadores
  (más DPS sin caer demasiado rápido).

## Cómo correrla en tu computadora

```bash
python3 -m venv .venv                 # crea el entorno virtual (solo la primera vez)
source .venv/bin/activate             # lo activa (cada vez que abras la terminal)
pip install -r requirements.txt       # instala las librerías (solo la primera vez)
python consultas/descargar_datos.py   # descarga los datos (solo la primera vez)
streamlit run app.py                  # abre la app en http://localhost:8501
```

## Qué hay en cada archivo

| Archivo | Qué hace |
|---|---|
| `app.py` | La página: controles, recomendación, gráfica, tabla, fuentes y limitaciones |
| `dps.py` | Todas las fórmulas: daño, DPS, TDO y jugadores mínimos |
| `incursiones.py` | Consulta las incursiones vigentes (LeekDuck; si falla, Serebii o Pokebase) |
| `consultas/descargar_datos.py` | Descarga los datos de PoGoAPI a `data/` |
| `consultas/descargar_megas.py` | Descarga las Megaevoluciones que ya salieron (DialgaDex) a `data/megas.json` |
| `consultas/verificar_cifras.py` | Imprime las cifras de un jefe para comprobarlas |
| `data/` | Los JSON descargados y la fecha de descarga |

## Rutina de trabajo en equipo

1. **Antes de empezar:** `git pull` (traer lo que subió la otra).
2. Trabajar y probar con `streamlit run app.py`.
3. **Al terminar:** `git add .` → `git commit -m "mensaje claro"` → `git push`.
4. Si el push es rechazado: `git pull` y luego `git push` otra vez.

**Reparto:** Martín → datos y modelo (`dps.py`, `consultas/`). Melissa → app y visualizaciones (`app.py`).
Las dos revisan el trabajo de la otra para poder explicar todo en la defensa.

## Fuentes

- PoGoAPI (https://pogoapi.net): estadísticas, ataques, tipos, clima. Fecha en `data/FECHA.txt`.
- DialgaDex (https://www.dialgadex.com, base pública https://github.com/mgrann03/pokemon-resources):
  Megaevoluciones y Regresiones Primigenias que ya salieron. Fecha en `data/megas.json`.
  El equipo lleva máximo 1 Mega, porque cada jugador solo puede tener 1 activa.
- LeekDuck (https://leekduck.com/raid-bosses/) y, de respaldo, Serebii
  (https://www.serebii.net/pokemongo/raidbattles.shtml) y Pokebase (https://pokebase.app/pokemon-go/raids):
  incursiones vigentes. La app las consulta cada hora y guarda la última lista en `data/jefes_vigentes.json` por si no hay internet.
- Bulbapedia, *Raid Battle (GO)*: vida, multiplicador y tiempo de cada nivel de incursión.
- Pokémon GO Hub (https://db.pokemongohub.net): referencia para comparar resultados.
Melissa conectada
