import math

class CuerpoGravitacional:
    """Clase para representar un cuerpo en un campo gravitacional"""
    G = 6.67430e-11  # Constante gravitacional (m^3 kg^-1 s^-2)
    
    def __init__(self, masa, posicion_x=0, posicion_y=0, velocidad_x=0, velocidad_y=0):
        self.masa = masa
        self.x = posicion_x
        self.y = posicion_y
        self.vx = velocidad_x
        self.vy = velocidad_y
        self.ax = 0
        self.ay = 0
    
    def calcular_fuerza_gravitacional(self, otro_cuerpo):
        """Calcula la fuerza gravitacional entre dos cuerpos"""
        dx = otro_cuerpo.x - self.x
        dy = otro_cuerpo.y - self.y
        distancia = math.sqrt(dx**2 + dy**2)
        
        if distancia == 0:
            return 0, 0
        
        fuerza = (self.G * self.masa * otro_cuerpo.masa) / (distancia**2)
        fx = (fuerza * dx) / distancia
        fy = (fuerza * dy) / distancia
        
        return fx, fy
    
    def actualizar_aceleracion(self, otros_cuerpos):
        """Actualiza la aceleración según todas las fuerzas gravitacionales"""
        self.ax = 0
        self.ay = 0
        
        for cuerpo in otros_cuerpos:
            if cuerpo != self:
                fx, fy = self.calcular_fuerza_gravitacional(cuerpo)
                self.ax += fx / self.masa
                self.ay += fy / self.masa
    
    def actualizar_posicion(self, dt):
        """Actualiza velocidad y posición (método de Euler)"""
        self.vx += self.ax * dt
        self.vy += self.ay * dt
        self.x += self.vx * dt
        self.y += self.vy * dt


# Ejemplo: Sistema Tierra-Luna
if __name__ == "__main__":
    tierra = CuerpoGravitacional(masa=5.972e24, posicion_x=0, posicion_y=0)
    luna = CuerpoGravitacional(masa=7.342e22, posicion_x=3.844e8, posicion_y=0, velocidad_y=1022)
    
    cuerpos = [tierra, luna]
    dt = 86400  # Un día en segundos
    
    print("Simulación de movimiento Tierra-Luna")
    for i in range(365):
        for cuerpo in cuerpos:
            cuerpo.actualizar_aceleracion(cuerpos)
        for cuerpo in cuerpos:
            cuerpo.actualizar_posicion(dt)
        
        if i % 30 == 0:
            print(f"Día {i}: Luna a {luna.x:.2e} m")