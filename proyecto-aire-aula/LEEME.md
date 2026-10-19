# Aire Aula — ventilación automática para el aula

Proyecto de la Parte 2: **Diseñamos una solución tecnológica**.

| Carpeta / archivo | Qué es |
|---|---|
| `aire_aula/aire_aula.ino` | Programa para el Arduino UNO (pegar en el editor de *Código → Texto* de Tinkercad) |
| `3d/stl/*.stl` | Las 4 piezas 3D listas para importar en Tinkercad o imprimir |
| `3d/generar_stl.py` | Script que genera los STL (por si quieren cambiar medidas) |
| `3d/vistas_piezas.png` | Vista de las 4 piezas |

---

## 1. El problema

**Qué pasa.** En invierno las aulas se cierran para no perder calor: 25 a 30 personas
respiran durante horas en un espacio chico con puertas y ventanas cerradas. El aire se
carga de dióxido de carbono (CO₂) y humedad. Nadie se da cuenta porque **el aire viciado
no se ve ni se huele** hasta que ya está muy cargado; la ventana se abre recién cuando
alguien se queja del calor o del olor.

**A quién afecta.** A estudiantes y docentes. Con mucho CO₂ aparecen sueño, dolor de
cabeza y falta de concentración, justo en horas de clase. Además, un aula sin ventilar
facilita el contagio de enfermedades respiratorias (gripe, resfríos, COVID), que se
transmiten por el aire compartido.

**Por qué resolverlo.** Abrir la ventana todo el tiempo desperdicia calefacción y da frío;
no abrirla nunca empeora el aire. Hace falta **medir** y **ventilar sólo cuando hace falta**,
sin depender de que alguien se acuerde.

## 2. La solución propuesta

Un dispositivo que se cuelga en la pared del aula y:

1. **Mide** la calidad del aire (sensor de gas) y la temperatura (sensor TMP36).
2. **Muestra** el estado en una pantalla LCD y con un semáforo de LEDs
   (verde = bueno, amarillo = regular, rojo = malo).
3. **Ventila sola**: un servomotor abre una compuerta de ventilación (a escala, representa
   la banderola de la ventana): cerrada si el aire está bien, a medias si está regular y
   abierta del todo si está malo o si hace más de 28 °C.
4. **Avisa**: si el aire está malo suena una alarma intermitente. Un pulsador la silencia
   por 1 minuto (el LED rojo y la compuerta siguen funcionando).

| Estado | Valor del sensor | LED | Compuerta | Alarma |
|---|---|---|---|---|
| BUENO | menos de 250 | verde | cerrada (0°) | no |
| REGULAR | 250 a 399 | amarillo | media (45°) | no |
| MALO | 400 o más | rojo | abierta (90°) | pitido cada 1 s |
| Calor (más de 28 °C) | cualquiera | según aire | abierta (90°) | según aire |

## 3. Diseño 3D

Son 4 piezas, cada una con una función concreta:

![Piezas](3d/vistas_piezas.png)

**1. Caja base** (130 × 100 × 45 mm, paredes de 2,5 mm) — se atornilla a la pared.
- 4 postes en la posición exacta de los agujeros del Arduino UNO, para que la placa no toque nada.
- Agujeros en la pared izquierda para el cable USB y la ficha de alimentación.
- **Ranuras abajo y arriba**: el aire del aula entra por abajo, pasa por el sensor y sale
  por arriba (el aire caliente sube). Sin esto el sensor mediría el aire encerrado en la caja.
- 2 ojales con ranura atrás para colgarla de dos tornillos.
- Agujero a la derecha para el cable que va al servo de la compuerta.

**2. Tapa frontal** — encastra a presión en la caja (tiene un labio con 0,3 mm de holgura).
- Ventana para la pantalla LCD y 4 postes para atornillarla.
- 3 agujeros de 5 mm para los LEDs del semáforo y uno de 12,5 mm para el pulsador.
- Rejilla para que se escuche el buzzer y rejilla frente al sensor de gas.

**3. Marco de la compuerta** (110 × 100 × 4 mm) — va sobre la abertura de ventilación.
- Abertura de 80 × 60 mm por donde pasa el aire.
- Encastre para un servo SG90 con sus 2 tornillos.
- 2 orejas con agujero de 3 mm para el eje de la bisagra.

**4. Aleta** (84 × 64 mm) — tapa la abertura con 2 mm de sobra por lado.
- Tubo de bisagra: se le pasa un alambre de 3 mm que la une a las orejas del marco.
- Lengüeta con agujero donde se engancha una varilla de alambre que viene del brazo del servo:
  cuando el servo gira, empuja la aleta hacia afuera y la compuerta se abre.

**Cómo usarlas en Tinkercad:** *Importar* → elegir el `.stl` → quedan como una forma más
que pueden mover, agrandar o combinar. Si el docente pide que el diseño sea hecho a mano en
Tinkercad, las medidas de arriba alcanzan para armarlas con cajas y cilindros
(los agujeros son formas "hueco" agrupadas con la pieza).

Para imprimir: PLA, 0,2 mm de capa, 20 % de relleno. La tapa conviene imprimirla con la
cara exterior apoyada en la cama; la aleta, acostada como sale del archivo.

## 4. Circuito en Tinkercad

**Componentes:** Arduino Uno R3, placa de pruebas, sensor de gas, sensor de temperatura
(TMP36), LCD 16 × 2, potenciómetro 10 kΩ, micro servo, piezo, pulsador, 3 LEDs
(verde, amarillo, rojo), 4 resistencias de 220 Ω y 1 de 1 kΩ.

| Componente | Pata | Va a |
|---|---|---|
| **Sensor de gas** | A1, H1, A2 | 5V |
| | H2 | GND |
| | B1 | **A0** y además resistencia de 1 kΩ a GND |
| **TMP36** (cara plana hacia vos) | izquierda / centro / derecha | 5V / **A1** / GND |
| **LCD 16×2** | VSS, RW, K | GND |
| | VDD | 5V |
| | V0 (contraste) | pata central del potenciómetro (las otras a 5V y GND) |
| | A (luz) | 5V con resistencia de 220 Ω |
| | RS / E | **D12** / **D11** |
| | D4 / D5 / D6 / D7 | **D5** / **D4** / **D3** / **D2** |
| **Pulsador** | una pata / la opuesta | **D7** / GND (sin resistencia: se usa la interna) |
| **Piezo** | + / − | **D8** / GND |
| **Servo** | señal / + / − | **D9** / 5V / GND |
| **LED verde** | ánodo (pata doblada) | **D6** — cátodo por 220 Ω a GND |
| **LED amarillo** | ánodo | **D10** — cátodo por 220 Ω a GND |
| **LED rojo** | ánodo | **D13** — cátodo por 220 Ω a GND |

Consejo: unir 5V y GND del Arduino a las dos líneas largas de la placa de pruebas y
colgar todo de ahí. Cables rojos para 5V y negros para GND, así se revisa más rápido.

## 5. Programa y prueba en la simulación

El programa está en `aire_aula/aire_aula.ino`. En Tinkercad: **Código → Texto** → borrar
lo que haya → pegar todo el archivo → **Iniciar simulación**.

**Cómo funciona por dentro**
- Cada 200 ms lee los sensores. Al sensor de gas le saca el **promedio de las últimas 8
  lecturas** para que un valor suelto no dispare la alarma.
- Usa **histéresis**: para pasar de MALO a REGULAR el valor tiene que bajar hasta 380, no
  hasta 399. Así el semáforo y la compuerta no titilan cuando el valor está justo en el límite.
- El servo se mueve **de a 1 grado cada 15 ms** (la compuerta se abre suave).
- No usa `delay()` en el `loop()`: todo se maneja con `millis()`, así el botón responde
  aunque la alarma esté sonando.
- Por el **Monitor serie** manda los valores (`gas=… temp=… calidad=… servo=…`), útil para calibrar.

**Prueba en la simulación (hacer y anotar):**

| Acción en Tinkercad | Resultado esperado |
|---|---|
| Iniciar con el sensor de gas lejos (sin gas) | "BUENO", LED verde, compuerta cerrada |
| Acercar la nube del sensor de gas un poco | "REGULAR", LED amarillo, servo a 45° |
| Acercarla del todo | "MALO!", LED rojo, servo a 90°, pitido cada 1 s |
| Apretar el pulsador | Pantalla "MALO(mut)", deja de sonar 1 minuto |
| Alejar la nube | Vuelve a REGULAR y después a BUENO, la compuerta se cierra |
| Subir el TMP36 a más de 28 °C con aire bueno | LED verde pero compuerta abierta |

**Calibración (importante).** El valor que da el sensor de gas depende de la resistencia
de carga y de cómo lo simula Tinkercad. Si con el sensor "limpio" la pantalla ya marca
más de 250 (o si nunca llega a 400), mirar el número `G:` de la pantalla en aire limpio y
con gas al máximo, y cambiar `GAS_REGULAR` y `GAS_MALO` al principio del programa
(por ejemplo: limpio + 30 % del rango y limpio + 60 % del rango).

**Qué verificamos antes de entregarlo:** el programa compila para Arduino UNO sin errores
ni advertencias (usa 30 % de la memoria) y la lógica se probó en la computadora simulando
los sensores: los 6 casos de la tabla de arriba, más la histéresis, el fin del silencio
al minuto y el botón con aire bueno (que no debe hacer nada), dieron lo esperado. Falta probarlo dentro de Tinkercad con
el circuito armado, que es la parte que tienen que hacer ustedes.

## Limitaciones (para mencionar en la presentación)

- El sensor de gas de Tinkercad (tipo MQ) detecta gases en general, **no mide CO₂ de
  verdad**. En un aula real habría que usar un sensor de CO₂ (por ejemplo MH-Z19 o SCD30),
  que sí mide partes por millón: se recomienda ventilar por encima de 700–800 ppm.
- El servo SG90 mueve la compuerta a escala; para abrir una banderola real haría falta
  un motor más fuerte o un extractor de aire controlado con un relé.
