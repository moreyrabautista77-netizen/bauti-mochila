/*
  ALERTA DOBLE FILA — Cartel automático para la salida de la escuela
  ------------------------------------------------------------------
  Dos sensores ultrasónicos montados ARRIBA del carril (en un brazo del poste)
  miran hacia abajo. Si un auto queda parado debajo más de T_DOBLE_FILA
  segundos, ese punto de la cuadra está "en doble fila". Un auto que pasa tapa
  el sensor 1 o 2 segundos y no cuenta.

  El cartel está en la esquina ANTERIOR, donde el conductor todavía puede doblar:
    0 puntos en doble fila -> LED verde,    "CALLE LIBRE",       cartel PASE
    1 punto                -> LED amarillo, "DOBLE FILA:LENTO",  cartel PASE
    2 puntos               -> LED rojo,     "TOME OTRA CALLE",   cartel DESVIO
  El cartel de DESVIO queda al menos T_MIN_DESVIO para no girar a cada rato.

  El agente de tránsito prende y apaga el sistema con el pulsador
  (por ejemplo, sólo en el horario de salida).

  Conexiones (Arduino UNO, Tinkercad):
    Sensor A (inicio de cuadra)  TRIG -> D7,  ECHO -> D6,  VCC -> 5V, GND -> GND
    Sensor B (mitad de cuadra)   TRIG -> D10, ECHO -> D13, VCC -> 5V, GND -> GND
    LCD 16x2       RS->12, E->11, D4->5, D5->4, D6->3, D7->2, RW->GND
    Pulsador       D8 y GND (usa la resistencia interna, INPUT_PULLUP)
    Servo cartel   señal -> D9, rojo -> 5V, negro -> GND
    LED verde      A0 -> 220 Ω -> GND
    LED amarillo   A1 -> 220 Ω -> GND
    LED rojo       A2 -> 220 Ω -> GND
*/

#include <LiquidCrystal.h>
#include <Servo.h>

// ----- Pines -----
const int PIN_TRIG[2] = {7, 10};
const int PIN_ECHO[2] = {6, 13};
const int PIN_BOTON    = 8;
const int PIN_SERVO    = 9;
const int PIN_VERDE    = A0;
const int PIN_AMARILLO = A1;
const int PIN_ROJO     = A2;

// ----- Ajustes -----
// El sensor está a unos 300 cm del piso. Sobre el techo de un auto mide unos 150 cm.
const int DIST_AUTO_CM = 200;                // menos que esto = hay un auto debajo
const unsigned long T_DOBLE_FILA = 20000UL;  // parado más de 20 s = doble fila
const unsigned long T_LIBRE      = 2000UL;   // 2 s sin auto = el lugar se liberó
const unsigned long T_MIN_DESVIO = 30000UL;  // el cartel DESVIO queda al menos 30 s
const unsigned long LECTURA_MS   = 100;
const unsigned long PANTALLA_MS  = 500;

const int ANG_PASE   = 0;    // cara "PASE" hacia los autos
const int ANG_DESVIO = 180;  // cara "DESVIO" hacia los autos

// ----- Objetos -----
LiquidCrystal lcd(12, 11, 5, 4, 3, 2);
Servo cartel;

// ----- Estado de cada sensor -----
bool ocupado[2] = {false, false};
bool dobleFila[2] = {false, false};
unsigned long ocupadoDesde[2] = {0, 0};
unsigned long libreDesde[2] = {0, 0};
bool contandoLibre[2] = {false, false};
int distancia[2] = {0, 0};

// ----- Estado general -----
bool sistemaActivo = true;
int nivel = 0;                // cuántos puntos de la cuadra están en doble fila
int nivelMostrado = 0;        // lo que muestra el cartel (con el tiempo mínimo de DESVIO)
bool huboDesvio = false;
unsigned long ultimoDesvio = 0;
int anguloCartel = ANG_PASE;

unsigned long ultimaLectura = 0;
unsigned long ultimaPantalla = 0;
unsigned long ultimoCambioBoton = 0;
bool botonAntes = HIGH;

void setup() {
  for (int i = 0; i < 2; i++) {
    pinMode(PIN_TRIG[i], OUTPUT);
    pinMode(PIN_ECHO[i], INPUT);
  }
  pinMode(PIN_BOTON, INPUT_PULLUP);
  pinMode(PIN_VERDE, OUTPUT);
  pinMode(PIN_AMARILLO, OUTPUT);
  pinMode(PIN_ROJO, OUTPUT);

  cartel.attach(PIN_SERVO);
  cartel.write(ANG_PASE);

  lcd.begin(16, 2);
  lcd.print("ALERTA DOBLE");
  lcd.setCursor(0, 1);
  lcd.print("FILA  iniciando");

  Serial.begin(9600);
  delay(1000);
  lcd.clear();
}

void loop() {
  unsigned long ahora = millis();

  revisarBoton(ahora);

  if (ahora - ultimaLectura >= LECTURA_MS) {
    ultimaLectura = ahora;
    if (sistemaActivo) {
      for (int i = 0; i < 2; i++) actualizarSensor(i, ahora);
      calcularNivel(ahora);
    }
    actualizarCartel();
  }

  if (ahora - ultimaPantalla >= PANTALLA_MS) {
    ultimaPantalla = ahora;
    mostrarPantalla(ahora);
    enviarSerial();
  }
}

// Devuelve la distancia en cm, o 0 si no volvió el eco (no hay nada cerca)
int medirDistancia(int i) {
  digitalWrite(PIN_TRIG[i], LOW);
  delayMicroseconds(2);
  digitalWrite(PIN_TRIG[i], HIGH);
  delayMicroseconds(10);
  digitalWrite(PIN_TRIG[i], LOW);
  unsigned long duracion = pulseIn(PIN_ECHO[i], HIGH, 25000UL);
  return duracion / 58;
}

void actualizarSensor(int i, unsigned long ahora) {
  distancia[i] = medirDistancia(i);
  bool hayAuto = distancia[i] > 0 && distancia[i] < DIST_AUTO_CM;

  if (hayAuto) {
    contandoLibre[i] = false;
    if (!ocupado[i]) {
      ocupado[i] = true;
      ocupadoDesde[i] = ahora;
    }
  } else if (ocupado[i]) {
    // Un hueco corto (entre dos autos, o una lectura mala) no libera el lugar
    if (!contandoLibre[i]) {
      contandoLibre[i] = true;
      libreDesde[i] = ahora;
    }
    if (ahora - libreDesde[i] >= T_LIBRE) {
      ocupado[i] = false;
      dobleFila[i] = false;
      contandoLibre[i] = false;
    }
  }

  if (ocupado[i] && ahora - ocupadoDesde[i] >= T_DOBLE_FILA) {
    dobleFila[i] = true;
  }
}

void calcularNivel(unsigned long ahora) {
  nivel = dobleFila[0] + dobleFila[1];
  if (nivel == 2) {
    huboDesvio = true;
    ultimoDesvio = ahora;
  }
  if (huboDesvio && ahora - ultimoDesvio < T_MIN_DESVIO) {
    nivelMostrado = 2;
  } else {
    nivelMostrado = nivel;
  }
}

void actualizarCartel() {
  int angulo = ANG_PASE;
  if (sistemaActivo && nivelMostrado == 2) angulo = ANG_DESVIO;
  if (angulo != anguloCartel) {
    anguloCartel = angulo;
    cartel.write(anguloCartel);
  }

  digitalWrite(PIN_VERDE,    sistemaActivo && nivelMostrado == 0);
  digitalWrite(PIN_AMARILLO, sistemaActivo && nivelMostrado == 1);
  digitalWrite(PIN_ROJO,     sistemaActivo && nivelMostrado == 2);
}

// Cada pulsación prende o apaga el sistema. Al apagar se borra todo lo medido.
void revisarBoton(unsigned long ahora) {
  bool boton = digitalRead(PIN_BOTON);
  if (boton != botonAntes && ahora - ultimoCambioBoton > 50) {
    ultimoCambioBoton = ahora;
    if (boton == LOW) {
      sistemaActivo = !sistemaActivo;
      reiniciar();
      ultimaPantalla = ahora - PANTALLA_MS;  // actualizar la pantalla ya
    }
    botonAntes = boton;
  }
}

void reiniciar() {
  for (int i = 0; i < 2; i++) {
    ocupado[i] = false;
    dobleFila[i] = false;
    contandoLibre[i] = false;
  }
  nivel = 0;
  nivelMostrado = 0;
  huboDesvio = false;
}

// "---" libre, "12s" segundos que lleva parado un auto, "DF!" doble fila
void mostrarPunto(int i, unsigned long ahora) {
  if (dobleFila[i]) {
    lcd.print("DF!");
  } else if (ocupado[i]) {
    unsigned long seg = (ahora - ocupadoDesde[i]) / 1000;
    if (seg < 10) lcd.print(" ");
    lcd.print((int)seg);
    lcd.print("s");
  } else {
    lcd.print("---");
  }
}

void mostrarPantalla(unsigned long ahora) {
  lcd.setCursor(0, 0);
  if (!sistemaActivo) {
    lcd.print("SISTEMA APAGADO ");
    lcd.setCursor(0, 1);
    lcd.print("Agente: pulsar  ");
    return;
  }
  if (nivelMostrado == 0)      lcd.print("  CALLE LIBRE   ");
  else if (nivelMostrado == 1) lcd.print("DOBLE FILA:LENTO");
  else                         lcd.print("TOME OTRA CALLE ");

  lcd.setCursor(0, 1);
  lcd.print("A:");
  mostrarPunto(0, ahora);
  lcd.print("   B:");
  mostrarPunto(1, ahora);
  lcd.print("   ");
}

void enviarSerial() {
  Serial.print("activo=");
  Serial.print(sistemaActivo);
  Serial.print(" A=");
  Serial.print(distancia[0]);
  Serial.print("cm B=");
  Serial.print(distancia[1]);
  Serial.print("cm nivel=");
  Serial.print(nivel);
  Serial.print(" cartel=");
  Serial.println(nivelMostrado);
}
