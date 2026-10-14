# ==========================
#   Inline-"Modul": servo
# ==========================

try:
    import calliopemini as c3
except ImportError:
    import microbit as c3


class Servo:
    def __init__(self, board):
        self.board = board
        self._initialized = set()

    def _pin_from(self, anypin=None):
        if self.board is None:
            raise ImportError("Keine Calliope-/micro:bit-API gefunden.")

        if anypin is None:
            return getattr(self.board, "pin1", getattr(self.board, "P1"))

        if isinstance(anypin, str):
            if hasattr(self.board, anypin):
                return getattr(self.board, anypin)
            alt = "pin" + anypin[1:] if anypin.upper().startswith("P") else anypin
            if hasattr(self.board, alt):
                return getattr(self.board, alt)

        elif isinstance(anypin, int):
            name = "pin%d" % anypin
            if hasattr(self.board, name):
                return getattr(self.board, name)
            name = "P%d" % anypin
            if hasattr(self.board, name):
                return getattr(self.board, name)

        if hasattr(anypin, "write_analog"):
            return anypin

        raise ValueError("Pin nicht gefunden/unterstützt: %r" % (anypin,))

    def _ensure_50hz(self, pin):
        if id(pin) in self._initialized:
            return
        if hasattr(pin, "set_analog_period_microseconds"):
            pin.set_analog_period_microseconds(20000)
        elif hasattr(pin, "set_analog_period"):
            pin.set_analog_period(20)
        else:
            raise RuntimeError("PWM-Periode kann nicht gesetzt werden.")
        self._initialized.add(id(pin))

    def set_servo_angle(self, pin=None, angle=90):
        pin = self._pin_from(pin)
        self._ensure_50hz(pin)
        if angle < 0:
            angle = 0
        elif angle > 180:
            angle = 180
        duty = int((0.05 + (angle / 180.0) * 0.05) * 1023)
        pin.write_analog(duty)

    def set_servo_speed(self, pin=None, percent=0):
        pin = self._pin_from(pin)
        self._ensure_50hz(pin)
        if percent < -100:
            percent = -100
        elif percent > 100:
            percent = 100
        angle = int(90 + (percent / 100.0) * 90)
        self.set_servo_angle(pin, angle)

