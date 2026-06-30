import math
import pygame
import pygame_gui
import sys

class CuerpoGravitacional:
    G = 6.67430e-11
    
    def __init__(self, nombre, tipo, masa, x, y, vx, vy, color, radio_render):
        self.nombre = nombre
        self.tipo = tipo # 'Planeta', 'Estrella', 'Cometa'
        self.masa = masa
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.ax = 0
        self.ay = 0
        self.color = color
        self.radio_render = radio_render
        self.historial = []

    def calcular_fuerza(self, otro):
        dx = otro.x - self.x
        dy = otro.y - self.y
        distancia = math.sqrt(dx**2 + dy**2)
        if distancia == 0:
            return 0, 0, 0
        fuerza = (self.G * self.masa * otro.masa) / (distancia**2)
        fx = (fuerza * dx) / distancia
        fy = (fuerza * dy) / distancia
        return fx, fy, distancia

    def actualizar_fisica(self, otros_cuerpos, dt):
        self.ax = 0
        self.ay = 0
        for cuerpo in otros_cuerpos:
            if cuerpo != self:
                fx, fy, _ = self.calcular_fuerza(cuerpo)
                self.ax += fx / self.masa
                self.ay += fy / self.masa
        
        # Integración de Euler-Cromer (más estable que Euler simple)
        self.vx += self.ax * dt
        self.vy += self.ay * dt
        self.x += self.vx * dt
        self.y += self.vy * dt

        self.historial.append((self.x, self.y))
        if len(self.historial) > 800:
            self.historial.pop(0)

    def dibujar(self, ventana, escala, centro_x, centro_y):
        # Dibujar Trayectoria
        if len(self.historial) > 1:
            puntos = [(int(hx * escala + centro_x), int(hy * escala + centro_y)) for hx, hy in self.historial]
            pygame.draw.lines(ventana, (40, 45, 60), False, puntos, 1)
        
        # Dibujar Cuerpo
        px = int(self.x * escala + centro_x)
        py = int(self.y * escala + centro_y)
        pygame.draw.circle(ventana, self.color, (px, py), self.radio_render)

# --- CONFIGURACIÓN DE LA INTERFAZ ---
pygame.init()
ANCHO, ALTO = 1300, 750
ventana = pygame.display.set_mode((ANCHO, ALTO))
pygame.display.set_caption("Simulador Gravitacional de Chalupita v2.0")
reloj = pygame.time.Clock()

# Administrador de UI (Menús y Botones)
manager = pygame_gui.UIManager((ANCHO, ALTO))

# Dimensiones de paneles
ANCHO_CANVAS = 900
ANCHO_PIZARRA = 400
CENTRO_X = ANCHO_CANVAS // 2
CENTRO_Y = ALTO // 2
ESCALA = 270 / 1.5e11  # Ajustado para que 1 UA sean 270 píxeles

# FUENTES (Estilo Pizarra y Técnico)
fuente_titulo = pygame.font.SysFont("Courier New", 20, bold=True)
fuente_pizarra = pygame.font.SysFont("Courier New", 14)

# --- INICIALIZACIÓN DEL SISTEMA SOLAR ---
# Valores reales: Masas (kg), Distancias (m), Velocidades (m/s)
sol = CuerpoGravitacional("Sol", "Estrella", 1.989e30, 0, 0, 0, 0, (255, 200, 0), 16)
tierra = CuerpoGravitacional("Tierra", "Planeta", 5.972e24, 1.496e11, 0, 0, 29780, (0, 140, 255), 7)
marte = CuerpoGravitacional("Marte", "Planeta", 6.39e23, 2.279e11, 0, 0, 24077, (230, 80, 40), 5)
cometa = CuerpoGravitacional("Cometa Halley", "Cometa", 2.2e14, 0.58e11, 1e11, -22000, 12000, (180, 180, 180), 3)

cuerpos = [sol, tierra, marte, cometa]
cuerpo_seleccionado = tierra  # Por defecto empezamos viendo la Tierra

# --- MENÚ DE SELECCIÓN (UI) ---
lista_nombres = [c.nombre for c in cuerpos]
selector_cuerpo = pygame_gui.elements.UISelectionList(
    relative_rect=pygame.Rect((ANCHO_CANVAS + 20, 60), (360, 120)),
    item_list=lista_nombres,
    manager=manager
)

dt = 24 * 3600 # 1 día simulado por frame
ejecutando = True

while ejecutando:
    tiempo_delta = reloj.tick(60) / 1000.0
    ventana.fill((10, 10, 12)) # Fondo espacio

    # 1. EVENTOS DE INTERFAZ
    for evento in pygame.event.get():
        if evento.type == pygame.QUIT:
            ejecutando = False
        
        if evento.type == pygame_gui.UI_SELECTION_LIST_NEW_SELECTION:
            if evento.ui_element == selector_cuerpo:
                nombre_sel = evento.text
                cuerpo_seleccionado = next(c for c in cuerpos if c.nombre == nombre_sel)

        manager.process_events(evento)

    # 2. ACTUALIZACIÓN FÍSICA
    for c in cuerpos:
        c.actualizar_fisica(cuerpos, dt)

    manager.update(tiempo_delta)

    # 3. RENDERIZADO DEL CANVAS (ESPACIO SIMULADO)
    # Dibujamos una rejilla de fondo en el canvas
    for r in range(1, 4):
        pygame.draw.circle(ventana, (20, 22, 30), (CENTRO_X, CENTRO_Y), int(r * 100), 1)

    for c in cuerpos:
        c.dibujar(ventana, ESCALA, CENTRO_X, CENTRO_Y)

    # Línea divisoria de la Pizarra
    pygame.draw.line(ventana, (60, 60, 65), (ANCHO_CANVAS, 0), (ANCHO_CANVAS, ALTO), 2)
    
    # 4. RENDERIZADO DE LA PIZARRA (Derecha)
    # Fondo de la pizarra estilo "Greenboard/Darkboard" matemático
    pygame.draw.rect(ventana, (7, 24, 16), (ANCHO_CANVAS + 5, 5, ANCHO_PIZARRA - 10, ALTO - 10))
    pygame.draw.rect(ventana, (34, 197, 94), (ANCHO_CANVAS + 5, 5, ANCHO_PIZARRA - 10, ALTO - 10), 1)

    # Títulos de la interfaz
    txt_menu = fuente_titulo.render("SELECCIONAR CUERPO:", True, (255, 255, 255))
    ventana.blit(txt_menu, (ANCHO_CANVAS + 20, 25))

    txt_pizarra = fuente_titulo.render("PIZARRA DE ECUACIONES", True, (34, 197, 94))
    ventana.blit(txt_pizarra, (ANCHO_CANVAS + 20, 200))

    # --- CÁLCULO DE ECUACIONES EN TIEMPO REAL ---
    # Calculamos la fuerza instantánea respecto al objeto dominante (el Sol)
    fx, fy, dist_sol = cuerpo_seleccionado.calcular_fuerza(sol)
    fuerza_total = math.sqrt(fx**2 + fy**2)
    vel_total = math.sqrt(cuerpo_seleccionado.vx**2 + cuerpo_seleccionado.vy**2)
    acel_total = math.sqrt(cuerpo_seleccionado.ax**2 + cuerpo_seleccionado.ay**2)

    # Líneas de la pizarra matemática simulando LaTeX/Fórmulas dinámicas
    lineas_ecuaciones = [
        f"Cuerpo Activo: {cuerpo_seleccionado.nombre} ({cuerpo_seleccionado.tipo})",
        f"Masa (m)     : {cuerpo_seleccionado.masa:.3e} kg",
        "----------------------------------------",
        "1. LEY DE GRAVITACIÓN UNIVERSAL:",
        f"   Fg = (G * m1 * m2) / r²",
        f"   Fg = {fuerza_total:.4e} N",
        f"   Distancia al Sol (r): {dist_sol / 1.496e11:.3f} UA",
        "----------------------------------------",
        "2. SEGUNDA LEY DE NEWTON (Aceleración):",
        f"   a = Fg / m",
        f"   ax = {cuerpo_seleccionado.ax:.4f} m/s²",
        f"   ay = {cuerpo_seleccionado.ay:.4f} m/s²",
        f"   |a| = {acel_total:.4f} m/s²",
        "----------------------------------------",
        "3. ESTADO VECTORIAL EN TIEMPO REAL:",
        f"   Pos X : {cuerpo_seleccionado.x:.3e} m",
        f"   Pos Y : {cuerpo_seleccionado.y:.3e} m",
        f"   Vel V : {vel_total / 1000:.2f} km/s",
        "----------------------------------------",
        "4. MÉTODO DE INTEGRACIÓN NUMÉRICA:",
        f"   v(t+dt) = v(t) + a * dt  [dt={dt}s]",
        f"   x(t+dt) = x(t) + v * dt"
    ]

    # Imprimir las líneas en la pizarra con un color verde fosforescente matemático
    y_offset = 240
    for linea in lineas_ecuaciones:
        color_texto = (180, 240, 190) if ":" not in linea else (52, 211, 153)
        if "---" in linea: color_texto = (30, 90, 50)
        
        render_linea = fuente_pizarra.render(linea, True, color_texto)
        ventana.blit(render_linea, (ANCHO_CANVAS + 20, y_offset))
        y_offset += 22

    # Dibujar componentes de pygame_gui
    manager.draw_ui(ventana)

    pygame.display.flip()

pygame.quit()
sys.exit()