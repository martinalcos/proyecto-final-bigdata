"""
Íconos de los 18 tipos, dibujados a mano en SVG (24 x 24).

Siguen el estilo de las páginas de referencia (Pokebase, Serebii, PvPoke...):
un dibujo blanco y sencillo dentro de un círculo del color del tipo. Son
dibujos propios, no copias de las imágenes oficiales.

Los huecos (ojos del fantasma, agujero de la tuerca, etc.) se pintan con el
color del círculo (`fondo`), así el ícono se ve recortado.
"""

BLANCO = "#fff"

# Cada dibujo es una función que recibe el color del fondo y regresa el contenido del SVG.
DIBUJOS = {
    # Anillo
    "Normal": lambda f: f'<circle cx="12" cy="12" r="6.4" fill="none" stroke="{BLANCO}" stroke-width="3.4"/>',

    # Puño cerrado: palma + cuatro dedos + pulgar
    "Lucha": lambda f: (
        f'<rect x="5.5" y="5" width="13" height="14.5" rx="3.6" fill="{BLANCO}"/>'
        f'<g stroke="{f}" stroke-width="1.3" stroke-linecap="round">'
        f'<line x1="8.8" y1="5.6" x2="8.8" y2="10.4"/><line x1="12" y1="5.6" x2="12" y2="10.4"/>'
        f'<line x1="15.2" y1="5.6" x2="15.2" y2="10.4"/>'
        f'<path d="M5.9 12.4 H 12.6 C 13.8 12.4 13.8 14.8 12.6 14.8 H 9.6" fill="none"/></g>'
    ),

    # Dos alas
    "Volador": lambda f: (
        '<g fill="#fff">'
        '<path d="M11.2 18.5 C 7.2 18.2 3.4 14.6 2.4 8.2 C 4 9.6 5.6 10.2 7 10.3 C 5.8 9.2 5.2 7.8 5.2 6.2 '
        'C 7.2 8.6 9.4 9.4 11.2 9.8 Z"/>'
        '<path d="M12.8 18.5 C 16.8 18.2 20.6 14.6 21.6 8.2 C 20 9.6 18.4 10.2 17 10.3 C 18.2 9.2 18.8 7.8 18.8 6.2 '
        'C 16.8 8.6 14.6 9.4 12.8 9.8 Z"/></g>'
    ),

    # Gota de veneno con ojos y goteo
    "Veneno": lambda f: (
        f'<path fill="{BLANCO}" d="M12 3.2 C 16.8 3.2 19.4 6.6 19.4 10.2 C 19.4 13 17.6 15 16 15.6 V 18.6 '
        f'C 16 19.8 14.8 20.4 14 19.6 L 13.1 18.7 L 12 20.6 L 10.9 18.7 L 10 19.6 C 9.2 20.4 8 19.8 8 18.6 '
        f'V 15.6 C 6.4 15 4.6 13 4.6 10.2 C 4.6 6.6 7.2 3.2 12 3.2 Z"/>'
        f'<circle cx="9.4" cy="10.4" r="1.9" fill="{f}"/><circle cx="14.6" cy="10.4" r="1.9" fill="{f}"/>'
    ),

    # Montículo de tierra en capas
    "Tierra": lambda f: (
        f'<path fill="{BLANCO}" d="M2.8 19 L 8.6 6 H 15.4 L 21.2 19 Z"/>'
        f'<g stroke="{f}" stroke-width="1.5"><line x1="3" y1="11" x2="21" y2="11"/>'
        f'<line x1="3" y1="15.2" x2="21" y2="15.2"/></g>'
    ),

    # Roca con facetas
    "Roca": lambda f: (
        f'<path fill="{BLANCO}" d="M3.6 14.6 L 6.8 6.2 L 13.8 3.8 L 20.4 8.6 L 19.4 16.8 L 11.2 20.4 Z"/>'
        f'<path d="M6.8 6.2 L 11 12 L 19.4 16.8 M 11 12 L 11.2 20.4 M 11 12 L 13.8 3.8" '
        f'stroke="{f}" stroke-width="1.3" fill="none" stroke-linejoin="round"/>'
    ),

    # Escarabajo
    "Bicho": lambda f: (
        f'<g stroke="{BLANCO}" stroke-width="1.6" stroke-linecap="round" fill="none">'
        f'<path d="M10.4 5.6 L 8.2 2.8 M 13.6 5.6 L 15.8 2.8"/>'
        f'<path d="M6.6 11 L 3.6 9.6 M 6.4 14.6 L 3.4 15 M 7.4 18 L 5 20.2 M 17.4 11 L 20.4 9.6 '
        f'M 17.6 14.6 L 20.6 15 M 16.6 18 L 19 20.2"/></g>'
        f'<circle cx="12" cy="7.4" r="2.8" fill="{BLANCO}"/>'
        f'<ellipse cx="12" cy="14.6" rx="5.6" ry="6.4" fill="{BLANCO}"/>'
        f'<line x1="12" y1="8.6" x2="12" y2="20.8" stroke="{f}" stroke-width="1.3"/>'
    ),

    # Fantasma
    "Fantasma": lambda f: (
        f'<path fill="{BLANCO}" d="M5 20.4 V 11 C 5 6.6 8 3.4 12 3.4 C 16 3.4 19 6.6 19 11 V 20.4 '
        f'L 16.7 18.4 L 14.3 20.4 L 12 18.4 L 9.7 20.4 L 7.3 18.4 Z"/>'
        f'<ellipse cx="9.5" cy="10.8" rx="1.6" ry="2.2" fill="{f}"/>'
        f'<ellipse cx="14.5" cy="10.8" rx="1.6" ry="2.2" fill="{f}"/>'
    ),

    # Tuerca hexagonal
    "Acero": lambda f: (
        f'<path fill="{BLANCO}" fill-rule="evenodd" d="M12 3 L 19.8 7.5 V 16.5 L 12 21 L 4.2 16.5 V 7.5 Z '
        f'M 12 8.4 A 3.6 3.6 0 1 0 12 15.6 A 3.6 3.6 0 1 0 12 8.4 Z"/>'
    ),

    # Flama
    "Fuego": lambda f: (
        f'<path fill="{BLANCO}" d="M12 2.6 C 13 6.2 17.8 8.4 17.8 14 C 17.8 18 15.2 21 12 21 C 8.8 21 6.2 18.6 6.2 15 '
        f'C 6.2 12.4 7.6 10.6 8.8 9.6 C 8.8 11.6 9.6 12.8 10.8 13.2 C 10.2 9.6 11 5.8 12 2.6 Z"/>'
        f'<path fill="{f}" d="M12.2 13.4 C 13.6 15 14.8 16 14.8 17.6 C 14.8 19.2 13.6 20 12.2 20 '
        f'C 10.8 20 9.8 19 9.8 17.8 C 9.8 16.2 11.2 15.2 12.2 13.4 Z"/>'
    ),

    # Gota de agua con brillo
    "Agua": lambda f: (
        f'<path fill="{BLANCO}" d="M12 2.8 C 12 2.8 18.4 10 18.4 14.6 C 18.4 18.2 15.6 21 12 21 '
        f'C 8.4 21 5.6 18.2 5.6 14.6 C 5.6 10 12 2.8 12 2.8 Z"/>'
        f'<path d="M8.8 14.6 C 8.8 16.6 10.2 18 12 18.2" stroke="{f}" stroke-width="1.5" fill="none" '
        f'stroke-linecap="round"/>'
    ),

    # Hoja con nervadura
    "Planta": lambda f: (
        f'<path fill="{BLANCO}" d="M19.8 3.6 C 10.2 3.6 4.2 8 4.2 14.6 C 4.2 16.4 4.8 18 5.8 19.2 '
        f'C 12.8 19.4 19.8 14.6 19.8 3.6 Z"/>'
        f'<path d="M4.2 20.6 C 8 15.4 11.6 11.6 16.4 7.6" stroke="{f}" stroke-width="1.5" fill="none" '
        f'stroke-linecap="round"/>'
    ),

    # Rayo
    "Eléctrico": lambda f: (
        f'<path fill="{BLANCO}" d="M13.8 2.4 L 5.4 13.4 H 11.2 L 9.8 21.6 L 18.6 10 H 12.8 Z"/>'
    ),

    # Espiral
    "Psíquico": lambda f: (
        f'<path d="M12.4 12.2 A 1.6 1.6 0 0 1 10.8 13.8 A 3.2 3.2 0 0 1 7.6 10.6 A 4.8 4.8 0 0 1 12.4 5.8 '
        f'A 6.4 6.4 0 0 1 18.8 12.2 A 7.6 7.6 0 0 1 11.2 19.8" stroke="{BLANCO}" stroke-width="2.6" '
        f'fill="none" stroke-linecap="round"/>'
    ),

    # Copo de nieve
    "Hielo": lambda f: (
        f'<g stroke="{BLANCO}" stroke-width="2" stroke-linecap="round" fill="none">'
        f'<line x1="12" y1="3" x2="12" y2="21"/><line x1="4.2" y1="7.5" x2="19.8" y2="16.5"/>'
        f'<line x1="4.2" y1="16.5" x2="19.8" y2="7.5"/>'
        f'<path d="M9.6 4.6 L 12 6.6 L 14.4 4.6 M 9.6 19.4 L 12 17.4 L 14.4 19.4"/></g>'
    ),

    # Cabeza de dragón con cuerno
    "Dragón": lambda f: (
        f'<path fill="{BLANCO}" d="M3.4 15.4 L 7.2 9.8 L 6.6 3.6 L 11.2 8 L 15.6 7.4 L 21 10.6 L 16.4 12.6 '
        f'L 20.2 16.6 L 12.6 16.2 L 8.4 20.6 Z"/>'
        f'<circle cx="13.6" cy="10.4" r="1.3" fill="{f}"/>'
    ),

    # Luna menguante
    "Siniestro": lambda f: (
        f'<path fill="{BLANCO}" d="M14.4 3.2 A 9 9 0 1 0 20.8 16.2 A 7.4 7.4 0 0 1 14.4 3.2 Z"/>'
    ),

    # Estrella de cuatro puntas con destellos
    "Hada": lambda f: (
        f'<path fill="{BLANCO}" d="M10.6 3.4 C 11.2 8.6 12.8 10.2 18 10.8 C 12.8 11.4 11.2 13 10.6 18.2 '
        f'C 10 13 8.4 11.4 3.2 10.8 C 8.4 10.2 10 8.6 10.6 3.4 Z"/>'
        f'<path fill="{BLANCO}" d="M17.6 14.4 C 17.9 16.6 18.6 17.3 20.8 17.6 C 18.6 17.9 17.9 18.6 17.6 20.8 '
        f'C 17.3 18.6 16.6 17.9 14.4 17.6 C 16.6 17.3 17.3 16.6 17.6 14.4 Z"/>'
    ),
}


def svg_tipo(tipo, fondo):
    """SVG del ícono del tipo (solo el dibujo blanco; el círculo de color lo pone quien lo usa)."""
    dibujo = DIBUJOS.get(tipo)
    if dibujo is None:
        return ""
    return (f'<svg class="icono-tipo" viewBox="0 0 24 24" aria-hidden="true">{dibujo(fondo)}</svg>')
