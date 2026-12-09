import cv2
import serial
import serial.tools.list_ports
import time
import math
import mediapipe as mp

# ===== CONFIGURACION =====
PUERTO = None        # None = buscar el Arduino solo. 
BAUDRATE = 115200
CAMARA = 0           # Si no abre la camara, prueba con 1

# Mismos valores que en el Arduino
GARRA_ABIERTA = 60
GARRA_CERRADA = 140

ALPHA = 0.25  # Suavizado (0.1 = muy suave, 1.0 = sin suavizado)


# ===== BUSCAR Y CONECTAR ARDUINO =====
def buscar_puerto():
    puertos = list(serial.tools.list_ports.comports())
    print("Puertos encontrados:")
    for p in puertos:
        print(f"  {p.device} - {p.description}")
    claves = ("arduino", "ch340", "ch341", "usb-serial", "usb serial", "ttyacm", "ttyusb")
    for p in puertos:
        texto = f"{p.device} {p.description}".lower()
        if any(c in texto for c in claves):
            return p.device
    return puertos[0].device if puertos else None


def conectar():
    puerto = PUERTO or buscar_puerto()
    if not puerto:
        print("ERROR: no se encontro ningun Arduino. Revisa el cable USB.")
        return None
    try:
        ard = serial.Serial(puerto, BAUDRATE, timeout=0.1)
    except Exception as e:
        print(f"ERROR al abrir {puerto}: {e}")
        print("-> Cierra el Monitor Serie del Arduino IDE y vuelve a intentar.")
        return None

    # El Uno se reinicia al abrir el puerto; esperamos su mensaje "LISTO"
    print(f"Abriendo {puerto}, esperando al Arduino...")
    inicio = time.time()
    while time.time() - inicio < 4:
        linea = ard.readline().decode(errors="ignore").strip()
        if linea == "LISTO":
            print(f"Conectado al Arduino en {puerto}")
            return ard
    print(f"Aviso: no llego 'LISTO' desde {puerto}, se intentara usar de todos modos.")
    return ard


arduino = conectar()

# ===== MEDIAPIPE =====
mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils

hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=1,
    min_detection_confidence=0.5,
    min_tracking_confidence=0.5
)

cap = cv2.VideoCapture(CAMARA)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
if not cap.isOpened():
    print("ERROR: no se pudo abrir la camara. Cambia CAMARA = 1")


def distancia(p1, p2):
    return math.hypot(p2.x - p1.x, p2.y - p1.y)


def limitar(v, lo, hi):
    return max(lo, min(hi, v))


# Posicion suavizada (igual que el reposo del Arduino)
s1, s2, s3 = 90.0, 0.0, float(GARRA_ABIERTA)
ultimo_enviado = None
ultimo_envio_t = 0.0

print("--- CONTROL BRAZO ROBOTICO --- (presiona 'q' para salir)")

while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break

    frame = cv2.flip(frame, 1)
    results = hands.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))

    pinch_rel = None

    if results.multi_hand_landmarks:
        hand = results.multi_hand_landmarks[0]
        mp_drawing.draw_landmarks(
            frame, hand, mp_hands.HAND_CONNECTIONS,
            mp_drawing.DrawingSpec(color=(0, 0, 255), thickness=2, circle_radius=4),
            mp_drawing.DrawingSpec(color=(255, 255, 255), thickness=2))

        lm = hand.landmark
        wrist, palm = lm[0], lm[9]
        thumb_tip, index_tip = lm[4], lm[8]

        # SERVO 1 - Base (0 a 180): mano izquierda/derecha
        norm_x = limitar((palm.x - 0.2) / 0.6, 0.0, 1.0)
        target1 = (1.0 - norm_x) * 180

        # SERVO 2 - Alcance (0 a 60): mano arriba/abajo
        norm_y = limitar((palm.y - 0.15) / 0.50, 0.0, 1.0)
        target2 = norm_y * 60

        # SERVO 3 - Garra: pellizco pulgar-indice, normalizado al tamano de la mano
        tam_mano = max(distancia(wrist, palm), 1e-6)
        pinch_rel = distancia(thumb_tip, index_tip) / tam_mano
        norm_pinch = limitar((pinch_rel - 0.2) / 0.8, 0.0, 1.0)  # 0 = dedos juntos, 1 = abiertos
        target3 = GARRA_CERRADA + norm_pinch * (GARRA_ABIERTA - GARRA_CERRADA)

        # Suavizado para que no tiemble
        s1 += ALPHA * (target1 - s1)
        s2 += ALPHA * (target2 - s2)
        s3 += ALPHA * (target3 - s3)
    else:
        # Mantiene la ultima posicion, no regresa de golpe
        cv2.putText(frame, "MANO NO DETECTADA - Muestrala a la camara",
                    (10, 450), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

    angle1, angle2, angle3 = int(s1), int(s2), int(s3)

    # Envia si cambio algo, o cada 1 s para que el Arduino no suelte la garra
    actual = (angle1, angle2, angle3)
    ahora = time.time()
    if arduino and arduino.is_open:
        if actual != ultimo_enviado or ahora - ultimo_envio_t > 1.0:
            try:
                arduino.write(f"{angle1},{angle2},{angle3}\n".encode("utf-8"))
                ultimo_enviado = actual
                ultimo_envio_t = ahora
            except serial.SerialException:
                print("Se perdio la conexion con el Arduino (¿se desconecto o se reinicio?)")
                arduino = None

    # Info en pantalla
    estado = "ARDUINO OK" if arduino else "SIN ARDUINO"
    color_estado = (0, 255, 0) if arduino else (0, 0, 255)
    cv2.putText(frame, f"S1(Base): {angle1}d | S2(Alcance): {angle2}d | S3(Garra): {angle3}d",
                (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 0), 2)
    cv2.putText(frame, estado, (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color_estado, 2)
    if pinch_rel is not None:
        cv2.putText(frame, f"pinch_rel: {pinch_rel:.2f}",
                    (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 0), 2)

    cv2.imshow("Control Brazo Robotico", frame)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
if arduino:
    arduino.close()
cv2.destroyAllWindows()