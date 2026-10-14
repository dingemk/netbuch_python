
import calliopemini as c3
import servo      # <- holt dein Inline-Modul
from time import sleep

# Servo-Objekt erzeugen (WICHTIG!)
s = servo.Servo(c3)

while True:
    s.set_servo_angle(1, 0)
    sleep(1)
    s.set_servo_angle(1, 180)
    sleep(1)