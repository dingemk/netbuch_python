# hcsr04.py – HC-SR04 Abstandssensor für Calliope / micro:bit

# Board-API holen
try:
    import calliopemini as c3
except ImportError:
    import microbit as c3

# Zeitfunktionen (µs-Auflösung)
try:
    import utime as time
except ImportError:
    import time


class Hcsr04:
    """
    HC-SR04 Ultraschallsensor.

    Nutzung im Hauptprogramm:

        import hcsr04
        sensor = hcsr04.Hcsr04(c3)
        sensor.set_pins(1, 2)      # Trigger = P1, Echo = P2
        print(sensor.distance_cm())
    """

    def __init__(self, board):
        self.board = board
        self.trigger = None
        self.echo = None

    # -------------------------------------
    # Pin-Auflösung wie beim Servo-Modul
    # -------------------------------------
    def _resolve_pin(self, p):
        if p is None:
            raise ValueError("Pin fehlt")

        # schon ein Pin-Objekt?
        if hasattr(p, "read_digital") or hasattr(p, "write_digital"):
            return p

        # Zahl → pin0 / pin1 / pin2 …
        if isinstance(p, int):
            name = "pin%d" % p
            if hasattr(self.board, name):
                return getattr(self.board, name)

        # String → "pin1" / "P1" …
        if isinstance(p, str):
            if hasattr(self.board, p):
                return getattr(self.board, p)
            alt = "pin" + p[1:] if p.upper().startswith("P") else p
            if hasattr(self.board, alt):
                return getattr(self.board, alt)

        raise ValueError("Ungültiger Pin: %r" % (p,))

    # -------------------------------------
    # Pins setzen
    # -------------------------------------
    def set_pins(self, trigger_pin, echo_pin):
        self.trigger = self._resolve_pin(trigger_pin)
        self.echo = self._resolve_pin(echo_pin)

        # Trigger-Pin erstmal auf LOW
        self.trigger.write_digital(0)

        # Echo-Pin testweise lesen – muss read_digital können
        try:
            self.echo.read_digital()
        except Exception:
            raise ValueError("Echo-Pin unterstützt kein read_digital()")

    # -------------------------------------
    # Distanzmessung (cm)
    # -------------------------------------
    def distance_cm(self, timeout_us=30000):
        """
        Misst die Entfernung in Zentimetern.
        Gibt -1 zurück bei Timeout/Fehler.
        """
        if self.trigger is None or self.echo is None:
            raise RuntimeError("Pins zuerst per set_pins(trigger, echo) setzen!")

        # 1. Trigger-Puls (10 µs HIGH)
        self.trigger.write_digital(0)
        time.sleep_us(2)
        self.trigger.write_digital(1)
        time.sleep_us(10)
        self.trigger.write_digital(0)

        # 2. Auf HIGH warten
        start_wait = time.ticks_us()
        while self.echo.read_digital() == 0:
            if time.ticks_diff(time.ticks_us(), start_wait) > timeout_us:
                return -1  # kein Echo

        # 3. HIGH-Zeit messen
        pulse_start = time.ticks_us()
        while self.echo.read_digital() == 1:
            if time.ticks_diff(time.ticks_us(), pulse_start) > timeout_us:
                return -1  # Echo zu lang

        pulse_end = time.ticks_us()
        duration_us = time.ticks_diff(pulse_end, pulse_start)

        # 4. In Zentimeter umrechnen:
        # Standardformel: Entfernung (cm) = Zeit_us / 58
        distance = duration_us / 58.0

        return int(distance)