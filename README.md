# Control de Brazo Robótico por Visión Artificial

Un brazo robótico de 3 servomotores que **imita en tiempo real los movimientos de tu mano** usando la cámara de la laptop. La visión por computadora corre en Python (**OpenCV + MediaPipe Hands**) y envía los ángulos por **puerto serial** a un **Arduino Uno**.

## Cómo funciona

```
Cámara → OpenCV → MediaPipe Hands (landmarks) → ángulos
      → serial 115200 baud, "base,alcance,garra\n"
      → Arduino Uno + Sensor Shield v5.0 → 3 × MG90S
```

El Arduino responde `LISTO` al iniciar para que Python confirme la conexión.

| Servo | Pin | Función | Rango |
|---|---|---|---|
| 1 | D9 | Base | 0° – 180° |
| 2 | D10 | Alcance | 0° – 60° |
| 3 | D11 | Garra | 60° (abierta) – 140° (cerrada) |

**Seguridad integrada en el firmware**
- Los ángulos se limitan (`constrain`) a rangos calibrados; la garra nunca se fuerza más allá de sus topes.
- Si no llegan datos durante 3 s (Python cerrado o cable desconectado), la garra se suelta (`detach`) para no forzar el servo.
- Los servos se conectan uno por uno al arrancar para evitar caídas de voltaje por USB.

## Hardware

- Arduino Uno + Sensor Shield v5.0
- 3 × servomotores MG90S
- Laptop con cámara
- *Recomendado:* fuente externa de 5 V para los servos si notas reinicios o temblores (el prototipo funciona alimentado por USB).

## Estructura

```
├── arduino/BrazoRobotico/BrazoRobotico.ino   # Firmware
├── python/                                   # Visión artificial (ver nota)
└── docs/                                     # Demo, esquema
```

## Instalación

```bash
git clone https://github.com/JonyMan19/brazo-robotico-vision-artificial.git
cd brazo-robotico-vision-artificial/python
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
```

1. Abre `arduino/BrazoRobotico/BrazoRobotico.ino` en Arduino IDE y súbelo al Arduino Uno.
2. En el script de Python cambia el puerto (`COM3` → el tuyo).
3. Ejecuta el script y muestra tu mano a la cámara.

## Autor

**Jonathan Morales Jasso** · Ingeniería en Computación, UAEMéx
[LinkedIn](https://www.linkedin.com/in/jonathan-morales-jasso-7479a7260) · moralesjassoj@gmail.com

Licencia MIT.
