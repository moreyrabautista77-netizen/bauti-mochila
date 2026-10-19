"""Genera las 4 piezas STL del proyecto Aire Aula (medidas en mm).

Uso:  pip install manifold3d numpy  &&  python3 generar_stl.py
Las piezas salen en posición de impresión. Se pueden importar en Tinkercad
(Importar -> archivo .stl) para seguir modificándolas.
"""
import struct
from pathlib import Path

import numpy as np
from manifold3d import Manifold

SALIDA = Path(__file__).parent / "stl"


def caja(x, y, z, dx, dy, dz):
    return Manifold.cube([dx, dy, dz]).translate([x, y, z])


def cil(x, y, z, r, h, eje="z", seg=48):
    c = Manifold.cylinder(h, r, r, seg)
    if eje == "x":
        c = c.rotate([0, 90, 0])
    elif eje == "y":
        c = c.rotate([-90, 0, 0])
    return c.translate([x, y, z])


def unir(piezas):
    total = piezas[0]
    for p in piezas[1:]:
        total = total + p
    return total


# ---------- Pieza 1: caja base (va atornillada a la pared) ----------
ANCHO, ALTO, PROF, PARED = 130, 100, 45, 2.5


def caja_base():
    cuerpo = caja(0, 0, 0, ANCHO, ALTO, PROF) - caja(PARED, PARED, PARED, ANCHO - 2 * PARED, ALTO - 2 * PARED, PROF)

    # Postes para el Arduino UNO (agujeros de la placa, placa con esquina en x=8, y=8)
    ox, oy = 8, 8
    postes = []
    for hx, hy in [(14.0, 2.5), (15.3, 50.7), (66.1, 7.6), (66.1, 35.5)]:
        postes.append(cil(ox + hx, oy + hy, PARED, 3, 6) - cil(ox + hx, oy + hy, PARED, 1.4, 6.1))
    cuerpo = cuerpo + unir(postes)

    huecos = [
        # Pared izquierda: USB y ficha de alimentación del Arduino
        caja(-1, oy + 32, PARED + 6 + 1, PARED + 2, 13, 12),
        caja(-1, oy + 3, PARED + 6 + 1, PARED + 2, 10, 12),
        # Pared derecha: salida del cable del servo hacia la compuerta
        cil(ANCHO - PARED - 1, 70, 25, 3, PARED + 2, eje="x"),
        # Ojales para colgar en la pared (redondo + ranura hacia arriba)
        cil(30, 80, -1, 4, PARED + 2), caja(28, 80, -1, 4, 8, PARED + 2),
        cil(100, 80, -1, 4, PARED + 2), caja(98, 80, -1, 4, 8, PARED + 2),
    ]
    # Ranuras abajo y arriba: el aire entra por abajo, pasa por el sensor y sale por arriba
    for i in range(6):
        x = 78 + i * 7
        huecos.append(caja(x, -1, 10, 3, PARED + 2, 25))
        huecos.append(caja(x, ALTO - PARED - 1, 10, 3, PARED + 2, 25))
    return cuerpo - unir(huecos)


# ---------- Pieza 2: tapa frontal (pantalla, LEDs, botón, rejillas) ----------
def tapa_frontal():
    placa = caja(0, 0, 0, ANCHO, ALTO, PARED)
    holgura = 0.3
    labio = caja(PARED + holgura, PARED + holgura, PARED, ANCHO - 2 * (PARED + holgura), ALTO - 2 * (PARED + holgura), 4)
    labio = labio - caja(PARED + 2, PARED + 2, PARED - 0.1, ANCHO - 2 * (PARED + 2), ALTO - 2 * (PARED + 2), 5)
    tapa = placa + labio

    # Postes para el LCD 16x2 (placa 80x36, agujeros a 75x31)
    cx, cy = 65, 70
    for dx in (-37.5, 37.5):
        for dy in (-15.5, 15.5):
            tapa = tapa + (cil(cx + dx, cy + dy, PARED, 3, 5) - cil(cx + dx, cy + dy, PARED, 1.4, 5.1))

    huecos = [
        caja(cx - 36, cy - 13, -1, 72, 26, PARED + 2),     # ventana del LCD
        cil(95, 38, -1, 6.25, PARED + 2),                    # pulsador de 12 mm
    ]
    for x in (30, 45, 60):                                   # LEDs verde, amarillo, rojo
        huecos.append(cil(x, 38, -1, 2.6, PARED + 2))
    for ix in range(3):                                      # rejilla del buzzer
        for iy in range(3):
            huecos.append(cil(100 + ix * 5, 10 + iy * 5, -1, 1.2, PARED + 2))
    for i in range(5):                                       # rejilla del sensor de gas
        huecos.append(caja(15 + i * 8, 8, -1, 3, 16, PARED + 2))
    return tapa - unir(huecos)


# ---------- Pieza 3: marco de la compuerta (va en la ventana/banderola) ----------
M_ANCHO, M_ALTO, M_ESP = 110, 100, 4
PIVOTE_Y, PIVOTE_Z = 90, 7.5


def marco_compuerta():
    marco = caja(0, 0, 0, M_ANCHO, M_ALTO, M_ESP) - caja(15, 30, -1, 80, 60, M_ESP + 2)
    for x in (4, 98):                                        # orejas de la bisagra
        marco = marco + caja(x, PIVOTE_Y - 6, M_ESP, 8, 12, 8)
    marco = marco - cil(-1, PIVOTE_Y, PIVOTE_Z + M_ESP - 4, 1.6, M_ANCHO + 2, eje="x")
    marco = marco - caja(43.5, 8, -1, 23, 12.5, M_ESP + 2)  # encastre del servo SG90
    for x in (40, 70):                                       # tornillos del servo
        marco = marco - cil(x, 14.25, -1, 1, M_ESP + 2)
    for x, y in [(6, 6), (104, 6), (6, 60), (104, 60)]:      # para fijarlo al vidrio/marco
        marco = marco - cil(x, y, -1, 1.8, M_ESP + 2)
    return marco


# ---------- Pieza 4: aleta (se imprime acostada) ----------
def aleta():
    # 84 x 64: tapa la abertura de 80 x 60 con 2 mm de sobra por lado y entra entre las orejas (86 mm)
    largo, alto, esp = 84, 67.5, 2
    plancha = caja(0, 3.5, 0, largo, alto - 3.5, esp)
    tubo = cil(0, 3.5, 3.5, 3.5, largo, eje="x")             # tubo de la bisagra (eje de alambre de 3 mm)
    lengueta = caja(largo / 2 - 1.5, alto - 10, 0, 3, 8, 12)  # donde engancha la varilla del servo
    pieza = plancha + tubo + lengueta
    pieza = pieza - cil(-1, 3.5, 3.5, 1.6, largo + 2, eje="x")
    pieza = pieza - cil(largo / 2 - 3, alto - 6, 9, 1, 7, eje="x")
    return pieza


def guardar_stl(manifold, nombre):
    malla = manifold.to_mesh()
    v = np.asarray(malla.vert_properties)[:, :3]
    t = np.asarray(malla.tri_verts)
    SALIDA.mkdir(exist_ok=True)
    with open(SALIDA / nombre, "wb") as f:
        f.write(b"Aire Aula".ljust(80, b" "))
        f.write(struct.pack("<I", len(t)))
        for a, b, c in t:
            n = np.cross(v[b] - v[a], v[c] - v[a])
            n = n / (np.linalg.norm(n) or 1)
            f.write(struct.pack("<12fH", *n, *v[a], *v[b], *v[c], 0))
    print(f"{nombre}: {len(t)} triángulos, volumen {manifold.volume() / 1000:.1f} cm³")


if __name__ == "__main__":
    guardar_stl(caja_base(), "1_caja_base.stl")
    guardar_stl(tapa_frontal(), "2_tapa_frontal.stl")
    guardar_stl(marco_compuerta(), "3_marco_compuerta.stl")
    guardar_stl(aleta(), "4_aleta.stl")
