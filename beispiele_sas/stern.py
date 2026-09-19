import sas_pygame as sas

view = sas.createView(300,300,"red", "Stern")
stern = sas.Polygon([(150,10),(190,110),(290, 150),(190,190),(150, 290),(110,190),(10, 150),(110,110)], "yellow")
while view.running:
    view.step()
view.quit()