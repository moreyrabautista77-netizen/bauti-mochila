"""Genera las piezas STL del proyecto Alerta Doble Fila (medidas en mm).

Uso:  pip install manifold3d numpy  &&  python3 generar_stl.py
Las piezas se pueden importar en Tinkercad (Importar -> archivo .stl).
"""
import struct
from pathlib import Path

import numpy as np
from manifold3d import CrossSection, Manifold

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


# ---------- Pieza 1: caja del cartel (va en el poste de la esquina anterior) ----------
ANCHO, ALTO, PROF, PARED = 130, 100, 45, 2.5


def caja_cartel():
    cuerpo = caja(0, 0, 0, ANCHO, ALTO, PROF) - caja(PARED, PARED, PARED, ANCHO - 2 * PARED, ALTO - 2 * PARED, PROF)

    # Postes para el Arduino UNO (placa con esquina en x=8, y=8)
    ox, oy = 8, 8
    for hx, hy in [(14.0, 2.5), (15.3, 50.7), (66.1, 7.6), (66.1, 35.5)]:
        cuerpo = cuerpo + (cil(ox + hx, oy + hy, PARED, 3, 6) - cil(ox + hx, oy + hy, PARED, 1.4, 6.1))

    huecos = [
        # Pared izquierda: USB y ficha de alimentación del Arduino
        caja(-1, oy + 32, PARED + 7, PARED + 2, 13, 12),
        caja(-1, oy + 3, PARED + 7, PARED + 2, 10, 12),
        # Pared de arriba: el servo entra por esta ranura y el cartel gira encima de la caja
        caja(53.5, ALTO - PARED - 1, 15, 23, PARED + 2, 12.7),
        cil(51.25, ALTO - PARED - 1, 21.35, 1, PARED + 2, eje="y"),
        cil(78.75, ALTO - PARED - 1, 21.35, 1, PARED + 2, eje="y"),
        # Pared de abajo: entrada de los cables de los dos sensores
        cil(100, -1, 22, 4, PARED + 2, eje="y"),
        # Ojales para colgar en el poste o la pared
        cil(30, 80, -1, 4, PARED + 2), caja(28, 80, -1, 4, 8, PARED + 2),
        cil(100, 80, -1, 4, PARED + 2), caja(98, 80, -1, 4, 8, PARED + 2),
    ]
    return cuerpo - unir(huecos)


# ---------- Pieza 2: tapa frontal (pantalla, semáforo, pulsador del agente) ----------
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

    huecos = [caja(cx - 36, cy - 13, -1, 72, 26, PARED + 2)]   # ventana del LCD
    for y in (38, 26, 14):                                     # semáforo vertical: rojo, amarillo, verde
        huecos.append(cil(25, y, -1, 2.6, PARED + 2))
    huecos.append(cil(100, 26, -1, 6.25, PARED + 2))           # pulsador del agente (12 mm)
    return tapa - unir(huecos)


# ---------- Pieza 3: cartel giratorio (se encastra en el eje del servo) ----------
def flecha_recta():
    """Flecha hacia arriba = PASE."""
    return CrossSection([[(-3, 0), (3, 0), (3, 18), (9, 18), (0, 30), (-9, 18), (-3, 18)]])


def flecha_desvio():
    """Flecha que dobla = DESVÍO."""
    return CrossSection([[(-12, 0), (-6, 0), (-6, 16), (6, 16), (6, 10), (16, 19), (6, 28), (6, 22), (-12, 22)]])


def relieve(seccion, x, z, y_cara, hacia_afuera):
    # La sección se dibuja en XY y se para en el plano XZ, pegada a la cara del cartel
    s = seccion.extrude(1.2).rotate([90, 0, 0])   # queda entre y=-1.2 e y=0
    if hacia_afuera > 0:
        s = s.mirror([0, 1, 0])                    # queda entre y=0 e y=1.2
    return s.translate([x, y_cara, z])


def cartel_giratorio():
    ancho, alto, esp = 80, 45, 3
    base_z = 12
    placa = caja(-ancho / 2, -esp / 2, base_z, ancho, esp, alto)
    cubo = cil(0, 0, 0, 5.5, base_z + 2)                       # cubo que baja hasta el servo
    pieza = placa + cubo
    pieza = pieza + relieve(flecha_recta(), 0, base_z + 7, -esp / 2, -1)
    pieza = pieza + relieve(flecha_desvio(), 0, base_z + 8, esp / 2, 1)
    pieza = pieza - cil(0, 0, -1, 2.35, 7)                     # eje estriado del SG90 (entra a presión)
    pieza = pieza - cil(0, 0, -1, 1, base_z + 4)               # tornillo del servo
    return pieza


# ---------- Pieza 4: poste con brazo y soporte del sensor (imprimir 2) ----------
def poste_sensor():
    lado, canal, alto, largo = 14, 8, 220, 140
    base = caja(-40, -40, 0, 80, 80, 5)
    for x, y in [(-30, -30), (30, -30), (-30, 30), (30, 30)]:
        base = base - cil(x, y, -1, 2.25, 7)
    poste = caja(-lado / 2, -lado / 2, 5, lado, lado, alto - 5)
    brazo = caja(-lado / 2, -lado / 2, alto - lado, largo, lado, lado)
    pieza = base + poste + brazo

    # Cuna para el HC-SR04, colgando de la punta del brazo con los "ojos" hacia abajo
    fx = largo - lado / 2 - 26
    cuna = caja(fx, -27, alto - lado - 16, 26, 54, 3)                  # piso con los agujeros
    for y in (-27, 24):
        cuna = cuna + caja(fx, y, alto - lado - 16, 26, 3, 16)         # paredes laterales
    cuna = cuna + caja(fx, -27, alto - lado - 3, 26, 54, 3)            # techo pegado al brazo
    cuna = cuna - cil(fx + 13, -13, alto - lado - 17, 8.25, 5)
    cuna = cuna - cil(fx + 13, 13, alto - lado - 17, 8.25, 5)
    pieza = pieza + cuna

    # Canal interno para el cable: entra por la cuna, recorre el brazo y sale abajo del poste
    pieza = pieza - caja(-canal / 2, -canal / 2, 15, canal, canal, alto - lado + canal / 2 - 12)
    pieza = pieza - caja(-canal / 2, -canal / 2, alto - lado + 3, largo - 4, canal, canal)
    pieza = pieza - caja(-lado / 2 - 1, -canal / 2, 15, lado / 2 + 1, canal, 12)  # salida lateral abajo
    pieza = pieza - caja(fx + 9, -canal / 2, alto - lado - 4, 8, canal, 8)        # bajada a la cuna
    return pieza


def guardar_stl(manifold, nombre):
    malla = manifold.to_mesh()
    v = np.asarray(malla.vert_properties)[:, :3]
    t = np.asarray(malla.tri_verts)
    SALIDA.mkdir(exist_ok=True)
    with open(SALIDA / nombre, "wb") as f:
        f.write(b"Alerta Doble Fila".ljust(80, b" "))
        f.write(struct.pack("<I", len(t)))
        for a, b, c in t:
            n = np.cross(v[b] - v[a], v[c] - v[a])
            n = n / (np.linalg.norm(n) or 1)
            f.write(struct.pack("<12fH", *n, *v[a], *v[b], *v[c], 0))
    print(f"{nombre}: {len(t)} triángulos, volumen {manifold.volume() / 1000:.1f} cm³")


if __name__ == "__main__":
    guardar_stl(caja_cartel(), "1_caja_cartel.stl")
    guardar_stl(tapa_frontal(), "2_tapa_frontal.stl")
    guardar_stl(cartel_giratorio(), "3_cartel_giratorio.stl")
    guardar_stl(poste_sensor(), "4_poste_sensor_x2.stl")
