from jturtle import *
# Beschreibe diese Funktion …
def kreis():
  repeat 90:
    forward(6)
    right(4)

hideturtle()
pencolor('green')
repeat 36:
  kreis()
  right(10)
