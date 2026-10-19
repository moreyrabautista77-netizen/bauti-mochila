/*
  AIRE AULA — Monitor de calidad de aire con ventilación automática
  ---------------------------------------------------------------
  Lee un sensor de gas (aire viciado) y un sensor de temperatura TMP36.
  Según la calidad del aire:
    - BUENO   -> LED verde, compuerta cerrada.
    - REGULAR -> LED amarillo, compuerta a medio abrir.
    - MALO    -> LED rojo, compuerta abierta y alarma sonora.
  Si hace calor (más de TEMP_CALOR) abre la compuerta aunque el aire esté bien.
  El pulsador silencia la alarma por un rato (el LED rojo sigue encendido).

  Conexiones (Arduino UNO, Tinkercad):
    Sensor de gas  B1 -> A0  (+ resistencia de 1 kΩ de B1 a GND)
                   A1, H1, A2 -> 5V   |   H2 -> GND
    TMP36          pata izq. -> 5V, centro -> A1, pata der. -> GND
    LCD 16x2       RS->12, E->11, D4->5, D5->4, D6->3, D7->2, RW->GND
    Pulsador       D7 y GND (usa la resistencia interna, INPUT_PULLUP)
    Piezo          D8 (+) y GND (-)
    Servo          señal -> D9, rojo -> 5V, negro -> GND
    LED verde      D6  -> 220 Ω -> GND
    LED amarillo   D10 -> 220 Ω -> GND
    LED rojo       D13 -> 220 Ω -> GND
*/

#include <LiquidCrystal.h>
#include <Servo.h>

// ----- Pines -----
const int PIN_GAS      = A0;
const int PIN_TEMP     = A1;
const int PIN_BOTON    = 7;
const int PIN_BUZZER   = 8;
const int PIN_SERVO    = 9;
const int PIN_VERDE    = 6;
const int PIN_AMARILLO = 10;
const int PIN_ROJO     = 13;

// ----- Ajustes (calibrar con el valor que muestra la pantalla) -----
const int GAS_REGULAR = 250;   // desde acá el aire es "regular"
const int GAS_MALO    = 400;   // desde acá el aire es "malo"
const int HISTERESIS  = 20;    // evita que titile cuando el valor está justo en el límite
const float TEMP_CALOR = 28.0; // °C: por encima abre para refrescar

const int ANG_CERRADO = 0;
const int ANG_MEDIO   = 45;
const int ANG_ABIERTO = 90;

const unsigned long SILENCIO_MS = 60000UL; // 1 minuto sin alarma tras pulsar
const unsigned long LECTURA_MS  = 200;     // cada cuánto se leen los sensores
const unsigned long PANTALLA_MS = 500;     // cada cuánto se actualiza el LCD

// ----- Objetos -----
LiquidCrystal lcd(12, 11, 5, 4, 3, 2);
Servo compuerta;

// ----- Estado -----
const int BUENO = 0, REGULAR = 1, MALO = 2;
int calidad = BUENO;

const int N_PROM = 8;          // promedio de las últimas 8 lecturas
int lecturasGas[N_PROM];
int indiceGas = 0;

int gas = 0;
float temperatura = 0;
int anguloActual = ANG_CERRADO;
int anguloObjetivo = ANG_CERRADO;

bool silenciado = false;
unsigned long inicioSilencio = 0;
unsigned long ultimaLectura = 0;
unsigned long ultimaPantalla = 0;
unsigned long ultimoPasoServo = 0;
bool botonAntes = HIGH;

void setup() {
  pinMode(PIN_BOTON, INPUT_PULLUP);
  pinMode(PIN_BUZZER, OUTPUT);
  pinMode(PIN_VERDE, OUTPUT);
  pinMode(PIN_AMARILLO, OUTPUT);
  pinMode(PIN_ROJO, OUTPUT);

  compuerta.attach(PIN_SERVO);
  compuerta.write(ANG_CERRADO);

  lcd.begin(16, 2);
  lcd.print("  AIRE  AULA");
  lcd.setCursor(0, 1);
  lcd.print("Iniciando...");

  Serial.begin(9600);

  // Llena el promedio con la primera lectura para no arrancar en cero
  int primera = analogRead(PIN_GAS);
  for (int i = 0; i < N_PROM; i++) lecturasGas[i] = primera;

  delay(1000);
  lcd.clear();
}

void loop() {
  unsigned long ahora = millis();

  if (ahora - ultimaLectura >= LECTURA_MS) {
    ultimaLectura = ahora;
    leerSensores();
    calidad = clasificar(gas, calidad);
    decidirCompuerta();
    actualizarLeds();
  }

  revisarBoton(ahora);
  moverServoDeAPoco(ahora);
  manejarAlarma(ahora);

  if (ahora - ultimaPantalla >= PANTALLA_MS) {
    ultimaPantalla = ahora;
    mostrarPantalla();
    enviarSerial();
  }
}

void leerSensores() {
  lecturasGas[indiceGas] = analogRead(PIN_GAS);
  indiceGas = (indiceGas + 1) % N_PROM;
  long suma = 0;
  for (int i = 0; i < N_PROM; i++) suma += lecturasGas[i];
  gas = suma / N_PROM;

  // TMP36: 10 mV por °C, con 500 mV a 0 °C
  float voltios = analogRead(PIN_TEMP) * 5.0 / 1023.0;
  temperatura = (voltios - 0.5) * 100.0;
}

// Con histéresis: para bajar de nivel el valor tiene que bajar un poco más que el límite
int clasificar(int valor, int anterior) {
  if (valor >= GAS_MALO) return MALO;
  if (anterior == MALO && valor >= GAS_MALO - HISTERESIS) return MALO;
  if (valor >= GAS_REGULAR) return REGULAR;
  if (anterior != BUENO && valor >= GAS_REGULAR - HISTERESIS) return REGULAR;
  return BUENO;
}

void decidirCompuerta() {
  if (calidad == MALO || temperatura > TEMP_CALOR) {
    anguloObjetivo = ANG_ABIERTO;
  } else if (calidad == REGULAR) {
    anguloObjetivo = ANG_MEDIO;
  } else {
    anguloObjetivo = ANG_CERRADO;
  }
}

void actualizarLeds() {
  digitalWrite(PIN_VERDE,    calidad == BUENO);
  digitalWrite(PIN_AMARILLO, calidad == REGULAR);
  digitalWrite(PIN_ROJO,     calidad == MALO);
}

// Un paso de 1° cada 15 ms: la compuerta se mueve suave y sin frenar el resto del programa
void moverServoDeAPoco(unsigned long ahora) {
  if (anguloActual == anguloObjetivo) return;
  if (ahora - ultimoPasoServo < 15) return;
  ultimoPasoServo = ahora;
  anguloActual += (anguloObjetivo > anguloActual) ? 1 : -1;
  compuerta.write(anguloActual);
}

void revisarBoton(unsigned long ahora) {
  bool boton = digitalRead(PIN_BOTON);
  if (botonAntes == HIGH && boton == LOW && calidad == MALO) {
    silenciado = true;
    inicioSilencio = ahora;
  }
  botonAntes = boton;

  // El silencio termina por tiempo o cuando el aire deja de estar malo
  if (silenciado && (ahora - inicioSilencio >= SILENCIO_MS || calidad != MALO)) {
    silenciado = false;
  }
}

// Pitido intermitente: 200 ms sonando, 800 ms en silencio
void manejarAlarma(unsigned long ahora) {
  if (calidad == MALO && !silenciado && (ahora % 1000) < 200) {
    tone(PIN_BUZZER, 2000);
  } else {
    noTone(PIN_BUZZER);
  }
}

void mostrarPantalla() {
  lcd.setCursor(0, 0);
  if (calidad == BUENO)        lcd.print("BUENO    ");
  else if (calidad == REGULAR) lcd.print("REGULAR  ");
  else                         lcd.print(silenciado ? "MALO(mut)" : "MALO!    ");
  lcd.print("G:");
  lcd.print(gas);
  lcd.print("    ");  // borra restos si el número tiene menos cifras

  lcd.setCursor(0, 1);
  lcd.print(temperatura, 1);
  lcd.print((char)223);  // símbolo de grado
  lcd.print("C ");
  if (anguloObjetivo == ANG_ABIERTO)    lcd.print("ABIERTA ");
  else if (anguloObjetivo == ANG_MEDIO) lcd.print("MEDIA   ");
  else                                  lcd.print("CERRADA ");
}

void enviarSerial() {
  Serial.print("gas=");
  Serial.print(gas);
  Serial.print(" temp=");
  Serial.print(temperatura, 1);
  Serial.print(" calidad=");
  Serial.print(calidad);
  Serial.print(" servo=");
  Serial.println(anguloActual);
}
