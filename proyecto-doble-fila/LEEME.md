# Alerta Doble Fila — cartel automático para la salida de la escuela

Proyecto de la Parte 2: **Diseñamos una solución tecnológica**.

| Carpeta / archivo | Qué es |
|---|---|
| `doble_fila/doble_fila.ino` | Programa para el Arduino UNO (pegar en *Código → Texto* de Tinkercad) |
| `3d/stl/*.stl` | Las 4 piezas 3D para importar en Tinkercad o imprimir |
| `3d/generar_stl.py` | Script que genera los STL (por si quieren cambiar medidas) |
| `3d/vistas_piezas.png` | Vista de las 4 piezas |

---

## 1. El problema

**Qué pasa.** A la hora de salida de la escuela, padres y madres paran el auto en
**doble fila** para esperar a sus hijos. La cuadra queda con un solo carril (o ninguno).
Los autos que vienen detrás no lo saben hasta que ya doblaron y están adentro de la cuadra:
quedan atrapados, se arma una fila, empiezan las **bocinas** y algunos intentan pasar por
donde no hay lugar.

**A quién afecta.**
- A los **chicos que salen**: cruzan entre autos parados, donde los conductores no los ven.
- Al **personal de tránsito** de la escuela, que tiene que ordenar todo a mano: quién pasa,
  quién espera, cuándo cortar.
- A los **vecinos y conductores** que no tienen nada que ver con la escuela, que pierden tiempo
  y soportan el ruido.

**Por qué resolverlo.** El conductor sí tiene una salida: **doblar antes** y tomar otra calle.
Pero para eso necesita saber que la cuadra está trabada **cuando todavía está en la esquina
anterior**. Hoy esa información no le llega.

## 2. La solución propuesta

Un sistema con dos partes, unidas por un cable (en la maqueta):

1. **Dos postes con sensor** en la cuadra de la escuela (uno al principio y otro a la mitad).
   El sensor ultrasónico está **arriba, en un brazo, mirando hacia abajo** sobre el carril donde
   se forma la doble fila. Así no lo tapan los autos estacionados en la primera fila.
2. **Un cartel en la esquina anterior**, donde el conductor todavía puede doblar.

**Cómo distingue la doble fila de un auto que pasa.** Por el **tiempo**: un auto que pasa tapa
el sensor 1 o 2 segundos; uno en doble fila lo tapa 20 segundos o más. El programa cuenta
cuánto tiempo hay algo debajo de cada sensor.

| Puntos de la cuadra en doble fila | LED | Pantalla | Cartel giratorio |
|---|---|---|---|
| 0 | verde | CALLE LIBRE | PASE (flecha recta) |
| 1 | amarillo | DOBLE FILA:LENTO | PASE (flecha recta) |
| 2 | rojo | TOME OTRA CALLE | DESVÍO (flecha que dobla) |

- El cartel de **DESVÍO queda al menos 30 segundos** aunque la cuadra se libere, para que no
  gire a cada rato y confunda.
- El **agente de tránsito prende y apaga** el sistema con un pulsador: se usa en el horario de
  salida y no da avisos falsos el resto del día. El sistema **ayuda** al agente, no lo reemplaza.
- No hace ruido: el objetivo es que haya **menos** bocinas, no más.

## 3. Diseño 3D

![Piezas](3d/vistas_piezas.png)

**1. Caja del cartel** (130 × 100 × 45 mm) — va en el poste de la esquina anterior.
- 4 postes en la posición de los agujeros del Arduino UNO.
- Agujeros para el USB y la alimentación del Arduino.
- **Ranura arriba para el servo**: el servo queda adentro y su eje sale por arriba, donde se
  encastra el cartel giratorio.
- Agujero abajo para que entren los cables de los sensores.
- Ojales atrás para colgarla.

**2. Tapa frontal** — encastra a presión.
- Ventana para el LCD (con postes para atornillarlo).
- 3 agujeros en vertical para el **semáforo** (rojo arriba, amarillo, verde abajo), como un
  semáforo real.
- Agujero de 12 mm para el **pulsador del agente de tránsito**.

**3. Cartel giratorio** (80 × 45 mm) — tiene una flecha en relieve de cada lado:
**recta (PASE)** y **que dobla (DESVÍO)**. Abajo tiene un cubo que entra a presión en el eje
del servo SG90 y se asegura con el tornillo del servo. Al girar 180° muestra la otra cara.
Funciona aunque haya sol fuerte, cuando los LEDs casi no se ven.
En Tinkercad pueden agregarle las palabras "PASE" y "DESVÍO" con la forma *Texto*.

**4. Poste con sensor** (imprimir **2**, uno por sensor) — 220 mm de alto.
- Base con 4 agujeros para fijarla.
- **Brazo de 140 mm** que lleva el sensor por encima del carril.
- **Cuna para el HC-SR04** en la punta: los dos "ojos" del sensor pasan por los agujeros y
  miran hacia abajo.
- **Canal interno para el cable**: entra por la cuna, recorre el brazo, baja por el poste y
  sale por un costado cerca de la base. El cable queda protegido.

**Escala.** En una calle real el sensor iría a unos 3 m del piso. La maqueta impresa es más
chica (el sensor queda a unos 19 cm del piso de la maqueta): para probarla con autitos de
juguete hay que cambiar `DIST_AUTO_CM` en el programa (por ejemplo a 12).

**Impresión:** PLA, capa de 0,2 mm, 20 % de relleno. El poste conviene imprimirlo **acostado**
(apoyado sobre un costado) con soportes; la tapa, con la cara de afuera sobre la cama.

## 4. Circuito en Tinkercad

**Componentes:** Arduino Uno R3, placa de pruebas, **2 sensores de distancia ultrasónicos
(los de 4 patas: VCC, Trig, Echo, GND)**, LCD 16 × 2, potenciómetro 10 kΩ, micro servo,
pulsador, 3 LEDs (verde, amarillo, rojo) y 4 resistencias de 220 Ω.

| Componente | Pata | Va a |
|---|---|---|
| **Sensor A** (inicio de cuadra) | VCC / GND | 5V / GND |
| | Trig / Echo | **D7** / **D6** |
| **Sensor B** (mitad de cuadra) | VCC / GND | 5V / GND |
| | Trig / Echo | **D10** / **D13** |
| **LCD 16×2** | VSS, RW, K | GND |
| | VDD | 5V |
| | V0 (contraste) | pata central del potenciómetro (las otras a 5V y GND) |
| | A (luz) | 5V con resistencia de 220 Ω |
| | RS / E | **D12** / **D11** |
| | D4 / D5 / D6 / D7 | **D5** / **D4** / **D3** / **D2** |
| **Pulsador** (agente) | una pata / la opuesta | **D8** / GND (sin resistencia: se usa la interna) |
| **Servo** (cartel) | señal / + / − | **D9** / 5V / GND |
| **LED verde** | ánodo (pata doblada) | **A0** — cátodo por 220 Ω a GND |
| **LED amarillo** | ánodo | **A1** — cátodo por 220 Ω a GND |
| **LED rojo** | ánodo | **A2** — cátodo por 220 Ω a GND |

Los pines A0, A1 y A2 se usan como salidas comunes: en el Arduino UNO funcionan igual que los
digitales.

Consejo: unir 5V y GND del Arduino a las líneas largas de la placa de pruebas y colgar todo de
ahí. Cables rojos para 5V y negros para GND.

## 5. Programa y prueba en la simulación

El programa está en `doble_fila/doble_fila.ino`. En Tinkercad: **Código → Texto** → borrar lo
que haya → pegar todo el archivo → **Iniciar simulación**.

**Cómo funciona por dentro**
- Cada 100 ms mide la distancia de los dos sensores. Si mide **menos de 200 cm** hay un auto
  debajo (el sensor está a 300 cm del piso; sobre el techo de un auto mide unos 150 cm).
- Por cada sensor guarda **desde cuándo** hay un auto. Si pasan **20 segundos**, ese punto está
  en doble fila. La pantalla muestra los segundos que va contando (`A:12s`) y `DF!` cuando ya es
  doble fila.
- Un hueco de menos de **2 segundos** (por ejemplo, entre dos autos de una fila que avanza
  despacio) no libera el lugar. Si el carril está parado 20 segundos, para el que viene atrás
  da lo mismo que sea doble fila o un embotellamiento: la cuadra está trabada igual.
- No usa `delay()` en el `loop()`: todo se maneja con `millis()`, así el pulsador responde
  siempre.
- Por el **Monitor serie** manda las distancias y el nivel, útil para revisar.

**Prueba en la simulación** (en Tinkercad se hace clic en el sensor ultrasónico y se mueve el
objeto para cambiar la distancia):

| Acción en Tinkercad | Resultado esperado |
|---|---|
| Iniciar con los dos objetos lejos (300 cm o más) | "CALLE LIBRE", LED verde, servo en 0° |
| Acercar el objeto del sensor A a 150 cm y sacarlo a los 2 s | No cambia nada (un auto que pasa) |
| Dejar el objeto de A a 150 cm | La pantalla cuenta `A: 1s`, `A: 2s`…; a los 20 s `A:DF!`, LED amarillo, "DOBLE FILA:LENTO" |
| Dejar también el objeto de B a 150 cm 20 s | LED rojo, "TOME OTRA CALLE", servo gira a 180° (DESVÍO) |
| Alejar los dos objetos | Sigue en DESVÍO unos 30 s y después vuelve a "CALLE LIBRE" |
| Apretar el pulsador | "SISTEMA APAGADO", LEDs apagados, cartel en PASE |
| Apretar de nuevo | Vuelve a medir desde cero |

**Para la demostración en clase** conviene bajar los tiempos para no esperar tanto: por ejemplo
`T_DOBLE_FILA = 5000UL` (5 s) y `T_MIN_DESVIO = 10000UL` (10 s). Están al principio del programa.

**Qué verificamos antes de entregarlo:** el programa compila para Arduino UNO sin errores ni
advertencias (usa 23 % de la memoria) y la lógica se probó en la computadora simulando los
sensores y el pulsador. Dieron lo esperado los 7 casos de la tabla y además:
- una fila lenta con huecos cortos entre autos;
- autos parados con el sistema apagado (no hace nada);
- el sensor sin eco (lo toma como calle libre).

Falta probarlo dentro de Tinkercad con el circuito armado, que es la parte que tienen que hacer
ustedes.

## Limitaciones (para decir en la defensa)

- **El cartel no saca a nadie de la doble fila**: avisa para que los que vienen atrás no se
  metan en la cuadra. La solución de fondo es organizativa, por ejemplo una zona de
  "subo y bajo rápido" donde nadie espera estacionado. El dispositivo reduce el problema, no
  lo elimina.
- **En la maqueta los sensores y el cartel van unidos por cable.** En la calle están a una
  cuadra de distancia: haría falta un módulo de radio (por ejemplo nRF24L01 o LoRa) o que el
  sistema mande la información por internet. Tinkercad no tiene esos módulos.
- **El sensor ultrasónico** puede fallar con lluvia fuerte o viento. En la calle se usan
  sensores de radar o espiras magnéticas en el asfalto, que son los que detectan autos en los
  semáforos.
- Para instalarlo en la vía pública haría falta **permiso del municipio**. Se presenta como
  prototipo a escala y propuesta.
