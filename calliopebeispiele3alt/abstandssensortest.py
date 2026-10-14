import abstandsensor
from time import sleep

try:
    import calliopemini as c3
except ImportError:
    import microbit as c3

sensor = abstandsensor.Hcsr04(c3)
sensor.set_pins(1, 2)   # Trigger = P1, Echo = P2

while True:
    dist = sensor.distance_cm()
    print("Distanz:", dist, "cm")
    try:
        c3.display.scroll(str(dist))
    except:
        pass
    sleep(1)