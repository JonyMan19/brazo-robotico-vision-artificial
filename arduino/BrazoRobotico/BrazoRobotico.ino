
#include <Servo.h>

Servo servoBase;    // Servo 1 (Base)
Servo servoAlcance; // Servo 2 (Alcance)
Servo servoGarra;   // Servo 3 (Pinza)

const int PIN_SERVO1 = 9;
const int PIN_SERVO2 = 10;
const int PIN_SERVO3 = 11;

// ===== LIMITES CALIBRADOS =====
const int BASE_MIN = 0,     BASE_MAX = 180;
const int ALCANCE_MIN = 0,  ALCANCE_MAX = 60;
const int GARRA_ABIERTA = 60;
const int GARRA_CERRADA = 140;

// Si no llegan datos en este tiempo, la garra se suelta para no forzar
const unsigned long TIMEOUT_MS = 3000;
unsigned long ultimoDato = 0;
bool garraActiva = true;

void setup() {
  Serial.begin(115200);
  Serial.setTimeout(50);

  // Posiciones iniciales (antes de attach para que no den salto)
  servoBase.write(90);
  servoAlcance.write(0);
  servoGarra.write(GARRA_ABIERTA);

  // Se conectan uno por uno para no bajar el voltaje del USB
  servoBase.attach(PIN_SERVO1);
  delay(400);
  servoAlcance.attach(PIN_SERVO2);
  delay(400);
  servoGarra.attach(PIN_SERVO3);
  delay(400);

  ultimoDato = millis();
  Serial.println("LISTO");  // Python espera este mensaje para confirmar conexion
}

void loop() {
  if (Serial.available() > 0) {
    String input = Serial.readStringUntil('\n');
    input.trim();

    int a1, a2, a3;
    if (input.length() > 0 &&
        sscanf(input.c_str(), "%d,%d,%d", &a1, &a2, &a3) == 3) {

      a1 = constrain(a1, BASE_MIN, BASE_MAX);
      a2 = constrain(a2, ALCANCE_MIN, ALCANCE_MAX);
      a3 = constrain(a3, GARRA_ABIERTA, GARRA_CERRADA);  // Nunca fuerza la garra

      if (!garraActiva) {               // Si estaba suelta, se reconecta
        servoGarra.write(a3);
        servoGarra.attach(PIN_SERVO3);
        garraActiva = true;
      }

      servoBase.write(a1);
      servoAlcance.write(a2);
      servoGarra.write(a3);
      ultimoDato = millis();
    }
  }

  // Seguridad: si Python se cierra o se pierde la conexion, la garra deja de hacer fuerza
  if (garraActiva && millis() - ultimoDato > TIMEOUT_MS) {
    servoGarra.detach();
    garraActiva = false;
  }
}