import math
import pygame
import pygame_gui
import sys

class CuerpoGravitacional:
    # las meras Constantes
    G = 6.67430e-11      
    UA = 1.496e11         
    M_SOL = 1.989e30     

    def __init__(self, nombre, orden_nasa, masa, x, y, vx, vy, color_atmosfera, radio_render):
        # Propiedades de identidad y físicas
        self.nombre = nombre
        self.orden_nasa = orden_nasa
        self.masa = masa
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.ax = 0       
        self.ay = 0      
        
        # Propiedades visuales
        self.color_atmosfera = color_atmosfera
        self.radio_render = radio_render
        self.historial = [] # Almacena posiciones pasadas para dibujar la órbita
        
        # Radio medio para Kepler (asumiendo órbita casi circular)
        self.a_kepler = math.sqrt(x**2 + y**2)
        
        # Telemetría para calcular períodos orbitales
        self.tiempoTranscurrido = 0
        self.anguloInicial = math.atan2(y, x)
        self.anguloAcumulado = 0
        self.anguloAnterior = self.anguloInicial
        self.orbitaCompletada = False
        self.reporteTiempo = []

    def calcularPeriodoTeorico(self):
        # 3ra Ley de Kepler: T = 2 * pi * sqrt(r^3 / GM)
        if self.nombre == "Sol": return 0
        if self.nombre == "Luna":
            # Período respecto a la Tierra
            return 2 * math.pi * math.sqrt(((0.00257 * self.UA)**3) / (self.G * 5.972e24))
        # Período respecto al Sol
        return 2 * math.pi * math.sqrt((self.a_kepler**3) / (self.G * self.M_SOL))

    def calcular_fuerza(self, otro):
        # Ley de Gravitación Universal de Newton: F = G * (m1 * m2) / r^2
        dx = otro.x - self.x
        dy = otro.y - self.y
        distancia = math.sqrt(dx**2 + dy**2)
        if distancia == 0: return 0, 0, 0
        
        fuerza = (self.G * self.masa * otro.masa) / (distancia**2)
        # Descomposición vectorial de la fuerza
        return (fuerza * dx) / distancia, (fuerza * dy) / distancia, distancia

    def actualizar_fisica(self, otros_cuerpos, dt, animacionCorriendo):
        if not animacionCorriendo or self.orbitaCompletada: return
        self.ax = 0
        self.ay = 0
        
        # Sumatoria de fuerzas de todos los otros cuerpos
        for cuerpo in otros_cuerpos:
            if cuerpo != self:
                fx, fy, _ = self.calcular_fuerza(cuerpo)
                # Segunda Ley de Newton: a = F / m
                self.ax += fx / self.masa
                self.ay += fy / self.masa
                
        # Integración de Euler (actualizar velocidad y posición)
        self.vx += self.ax * dt
        self.vy += self.ay * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        
        # Guardar historial para el rastro de la órbita (límite de 500 puntos)
        self.historial.append((self.x, self.y))
        if len(self.historial) > 500: self.historial.pop(0)

        # Lógica para detectar si se completó un "año" (revolución completa)
        if self.nombre != "Sol":
            self.tiempoTranscurrido += dt
            if self.nombre == "Luna":
                tierra = next(c for c in otros_cuerpos if c.nombre == "Tierra")
                anguloActual = math.atan2(self.y - tierra.y, self.x - tierra.x)
            else:
                anguloActual = math.atan2(self.y, self.x)

            diff = anguloActual - self.anguloAnterior
            if diff < -math.pi: diff += 2 * math.pi
            if diff > math.pi: diff -= 2 * math.pi
            
            self.anguloAcumulado += diff
            self.anguloAnterior = anguloActual
            
            if abs(self.anguloAcumulado) >= 2 * math.pi:
                self.orbitaCompletada = True
                self.formatearTiempoOrbitas()

    def formatearTiempoOrbitas(self):
        # Convierte segundos de simulación a días, horas, minutos y segundos
        sTotal = self.tiempoTranscurrido
        dias = int(sTotal // (3600 * 24))
        sTotal %= (3600 * 24)
        horas = int(sTotal // 3600)
        sTotal %= 3600; minutos = int(sTotal // 60)
        segundos = int(sTotal % 60)
        
        tTeorico = self.calcularPeriodoTeorico()
        diasT = int(tTeorico // (3600 * 24))
        self.reporteTiempo = [
            "Simulación finalizada",
            f" Astro: {self.nombre} completó 1 revolución.",
            f" Realidad: {dias}d, {horas}h, {minutos}m, {segundos}s.",
            f" Teórico:  ~{diasT} días calculados."
        ]

    def dibujar(self, ventana, escala, cx, cy, pan_x, pan_y, es_seleccionado, fx_total, fy_total):
        # Transformar coordenadas de simulación a píxeles de pantalla
        px = int(self.x * escala + cx + pan_x)
        py = int(self.y * escala + cy + pan_y)
        
        # Dibujar rastro orbital
        if len(self.historial) > 1:
            puntos = [(int(hx * escala + cx + pan_x), int(hy * escala + cy + pan_y)) for hx, hy in self.historial]
            pygame.draw.lines(ventana, (25, 25, 45, 120), False, puntos, 1)
            
        # Dibuja el mero mero planet
        pygame.draw.circle(ventana, self.color_atmosfera, (px, py), self.radio_render)
        if es_seleccionado: pygame.draw.circle(ventana, (234, 179, 8), (px, py), self.radio_render + 4, 1)
        
        # eiquetas
        fuente_nombre = pygame.font.SysFont(["Arial", "Segoe UI", "sans-serif"], 12)
        ventana.blit(fuente_nombre.render(self.nombre, True, (228, 228, 231)), (px + self.radio_render + 5, py - 6))

        # Dibuja los vectores de fuerza y velocidad si el planeta está seleccionado
        if es_seleccionado:
            mag_linea = 70
            fg_mod = math.sqrt(fx_total**2 + fy_total**2)
            if fg_mod > 0: self.dibujar_flecha(ventana, px, py, px + (fx_total / fg_mod) * mag_linea, py + (fy_total / fg_mod) * mag_linea, (0, 255, 0))
            vel_mod = math.sqrt(self.vx**2 + self.vy**2)
            if vel_mod > 0: self.dibujar_flecha(ventana, px, py, px + (self.vx / vel_mod) * mag_linea, py + (self.vy / vel_mod) * mag_linea, (255, 0, 255))

    def dibujar_flecha(self, ventana, fx, fy, tx, ty, color):
        # Función auxiliar para dibujar la punta de la flecha de los vectores
        pygame.draw.line(ventana, color, (int(fx), int(fy)), (int(tx), int(ty)), 2)
        angulo = math.atan2(ty - fy, tx - fx)
        px1 = tx - 8 * math.cos(angulo - math.pi / 6)
        py1 = ty - 8 * math.sin(angulo - math.pi / 6)
        px2 = tx - 8 * math.cos(angulo + math.pi / 6)
        py2 = ty - 8 * math.sin(angulo + math.pi / 6)
        pygame.draw.polygon(ventana, color, [(int(tx), int(ty)), (int(px1), int(py1)), (int(px2), int(py2))])

def obtenerCuerposIniciales():
    # Inicialización de las condiciones reales del sistema solar (escala en metros y m/s)
    tierra_x = 1.000 * CuerpoGravitacional.UA
    tierra_vy = 29780
    distancia_luna_tierra = 0.00257 * CuerpoGravitacional.UA 
    velocidad_luna_relativa = 1022 
    
    return [
        CuerpoGravitacional("Sol", "0. Central", 1.989e30, 0, 0, 0, 0, (254, 240, 138), 15),
        CuerpoGravitacional("Mercurio", "1. Planeta", 3.301e23, 0.387 * CuerpoGravitacional.UA, 0, 0, 47400, (156, 163, 175), 4),
        CuerpoGravitacional("Venus", "2. Planeta", 4.867e24, 0.723 * CuerpoGravitacional.UA, 0, 0, 35020, (252, 211, 77), 6),
        CuerpoGravitacional("Tierra", "3. Planeta", 5.972e24, tierra_x, 0, 0, tierra_vy, (96, 165, 250), 7),
        CuerpoGravitacional("Luna", "3.1 Satélite", 7.342e22, tierra_x + distancia_luna_tierra, 0, 0, tierra_vy + velocidad_luna_relativa, (212, 212, 216), 3),
        CuerpoGravitacional("Marte", "4. Planeta", 6.390e23, 1.524 * CuerpoGravitacional.UA, 0, 0, 24070, (248, 113, 113), 5),
        CuerpoGravitacional("Jupiter", "5. Planeta", 1.898e27, 5.203 * CuerpoGravitacional.UA, 0, 0, 13070, (253, 186, 116), 12),
        CuerpoGravitacional("Saturno", "6. Planeta", 5.683e26, 9.537 * CuerpoGravitacional.UA, 0, 0, 9690, (244, 204, 112), 10),
        CuerpoGravitacional("Urano", "7. Planeta", 8.681e25, 19.191 * CuerpoGravitacional.UA, 0, 0, 6810, (147, 197, 253), 9),
        CuerpoGravitacional("Neptuno", "8. Planeta", 1.024e26, 30.069 * CuerpoGravitacional.UA, 0, 0, 5430, (99, 102, 241), 9)
    ]

# Configuración inicial de Pygame y la ventana UI
pygame.init()
info = pygame.display.Info()
ANCHO, ALTO = info.current_w, info.current_h
ventana = pygame.display.set_mode((ANCHO, ALTO), pygame.FULLSCREEN | pygame.NOFRAME)
pygame.display.set_caption("NASA Gravitacional v4.3")
reloj = pygame.time.Clock()
manager = pygame_gui.UIManager((ANCHO, ALTO))

# Áreas de  pantalla (Lienzo izquierdo para simulación, Barra lateral derecha para controles)
ANCHO_CANVAS = int(ANCHO * 0.62)
X_SIDEBAR = ANCHO_CANVAS + 20
CENTRO_X = ANCHO_CANVAS // 2
CENTRO_Y = ALTO // 2

cuerpos = obtenerCuerposIniciales()
cuerpoSeleccionado = cuerpos[3] 

ESCALA = 180 / CuerpoGravitacional.UA 
dt = 24 * 3600 # 1 día de simulación por frame por defecto
animacionActiva = True
detalleFormula = 0
mensajeAlerta = ""
tiempoAlerta = 0

# Variables pa arrastrar la cámara (paneo)
pan_x = 0
pan_y = 0
arrastrando_camara = False
ultima_pos_mouse = (0, 0)

# boton zoom, tiempo y espacio 
btn_zoomin = pygame_gui.elements.UIButton(relative_rect=pygame.Rect((X_SIDEBAR, 45), (110, 35)), text='Zoom +', manager=manager)
btn_zoomout = pygame_gui.elements.UIButton(relative_rect=pygame.Rect((X_SIDEBAR + 120, 45), (110, 35)), text='Zoom -', manager=manager)
btn_timein = pygame_gui.elements.UIButton(relative_rect=pygame.Rect((X_SIDEBAR + 240, 45), (120, 35)), text='Tiempo x2', manager=manager)
btn_timeout = pygame_gui.elements.UIButton(relative_rect=pygame.Rect((X_SIDEBAR + 370, 45), (120, 35)), text='Tiempo /2', manager=manager)

btn_play = pygame_gui.elements.UIButton(relative_rect=pygame.Rect((X_SIDEBAR, 95), (150, 35)), text='Iniciar', manager=manager)
btn_pause = pygame_gui.elements.UIButton(relative_rect=pygame.Rect((X_SIDEBAR + 160, 95), (150, 35)), text='Pausar', manager=manager)
btn_reset = pygame_gui.elements.UIButton(relative_rect=pygame.Rect((X_SIDEBAR + 320, 95), (170, 35)), text='Reiniciar', manager=manager)

# Selector de planetas
lista_nombres = [f"{c.orden_nasa} - {c.nombre}" for c in cuerpos]
selector = pygame_gui.elements.UISelectionList(relative_rect=pygame.Rect((X_SIDEBAR, 170), (490, 110)), item_list=lista_nombres, manager=manager)

# Configuración de tipografías
fuente_pizarra = pygame.font.SysFont(["Arial", "Segoe UI", "sans-serif"], 14)
fuente_titulo = pygame.font.SysFont(["Arial", "Segoe UI", "sans-serif"], 15, bold=True)
fuente_hud = pygame.font.SysFont(["Arial", "Segoe UI", "sans-serif"], 13)

# Cajas de fórmulas en la barra lateral
rect_box1 = pygame.Rect(X_SIDEBAR, 395, 510, 135)
rect_box2 = pygame.Rect(X_SIDEBAR, 542, 510, 135)
rect_box3 = pygame.Rect(X_SIDEBAR, 689, 510, 135)

ejecutando = True

# BUCLE PRINCIPAL DE LA SIMULACIÓN
while ejecutando:
    time_delta = reloj.tick(60) / 1000.0
    ventana.fill((5, 5, 10)) 

    
    if tiempoAlerta > 0:
        tiempoAlerta -= time_delta
        if tiempoAlerta <= 0:
            mensajeAlerta = ""

    # GESTIÓN DE EVENTOS
    for evento in pygame.event.get():
        if evento.type == pygame.QUIT: ejecutando = False
        if evento.type == pygame.KEYDOWN and evento.key == pygame.K_ESCAPE: ejecutando = False
            
       
        if evento.type == pygame.MOUSEBUTTONDOWN:
            if evento.button == 1:
                pos_mouse = evento.pos
                if pos_mouse[0] < ANCHO_CANVAS:
                    arrastrando_camara = True
                    ultima_pos_mouse = pos_mouse
                else:
                   
                    if cuerpoSeleccionado is not None:
                        if rect_box1.collidepoint(pos_mouse): detalleFormula = 1 if detalleFormula != 1 else 0
                        elif rect_box2.collidepoint(pos_mouse): detalleFormula = 2 if detalleFormula != 2 else 0
                        elif rect_box3.collidepoint(pos_mouse) and cuerpoSeleccionado.nombre != "Sol": detalleFormula = 3 if detalleFormula != 3 else 0

        if evento.type == pygame.MOUSEBUTTONUP:
            if evento.button == 1: arrastrando_camara = False

        if evento.type == pygame.MOUSEMOTION:
            if arrastrando_camara:
                pos_mouse = evento.pos
                dx = pos_mouse[0] - ultima_pos_mouse[0]
                dy = pos_mouse[1] - ultima_pos_mouse[1]
                pan_x += dx
                pan_y += dy
                ultima_pos_mouse = pos_mouse

     
        if evento.type == pygame_gui.UI_BUTTON_PRESSED:
            if evento.ui_element == btn_zoomin: ESCALA *= 1.5
            if evento.ui_element == btn_zoomout: ESCALA *= 0.6
            if evento.ui_element == btn_timein: dt *= 2
            if evento.ui_element == btn_timeout: dt *= 0.5
            if evento.ui_element == btn_play: 
                if cuerpoSeleccionado is not None:
                    animacionActiva = True
                    mensajeAlerta = ""
                else:
                    mensajeAlerta = "Seleccione primero un astro."
                    tiempoAlerta = 3.0
            if evento.ui_element == btn_pause: animacionActiva = False
            if evento.ui_element == btn_reset:
                cuerpos = obtenerCuerposIniciales()
                cuerpoSeleccionado = cuerpos[3] 
                ESCALA = 180 / CuerpoGravitacional.UA
                dt = 24 * 3600
                detalleFormula = 0
                animacionActiva = True
                mensajeAlerta = ""
                pan_x = 0
                pan_y = 0

       
        if evento.type == pygame_gui.UI_SELECTION_LIST_NEW_SELECTION:
            if evento.ui_element == selector:
                nombre_limpio = evento.text.split(" - ")[1]
                nombre_anterior = cuerpoSeleccionado.nombre if cuerpoSeleccionado is not None else None
                if nombre_anterior != nombre_limpio:
                    cuerpoSeleccionado = next(c for c in cuerpos if c.nombre == nombre_limpio)
                    detalleFormula = 0

        manager.process_events(evento)

    # ACTUALIZACIÓN FÍSICA
    if animacionActiva:
        for c in cuerpos:
            c.actualizar_fisica(cuerpos, dt, animacionActiva)
            # Pausar automáticamente si el cuerpo completó una órbita
            if cuerpoSeleccionado is not None and c == cuerpoSeleccionado and c.orbitaCompletada: 
                animacionActiva = False

    manager.update(time_delta)

    # DIBUJADO (RENDERIZADO)
   
    for r_guia in [50, 100, 160, 220, 290, 370, 440, 520]: 
        pygame.draw.circle(ventana, (16, 16, 26), (CENTRO_X + pan_x, CENTRO_Y + pan_y), r_guia, 1)
    
    # Calcular fuerzas del cuerpo seleccionado para los vectores
    fx_t, fy_t, dist_t = 0, 0, 0
    if cuerpoSeleccionado is not None:
        if cuerpoSeleccionado.nombre == "Luna":
            centroAtractor = next(c for c in cuerpos if c.nombre == "Tierra")
        else:
            centroAtractor = cuerpos[0]
        fx_t, fy_t, dist_t = cuerpoSeleccionado.calcular_fuerza(centroAtractor)

    
    for c in cuerpos: 
        c.dibujar(ventana, ESCALA, CENTRO_X, CENTRO_Y, pan_x, pan_y, (c == cuerpoSeleccionado), fx_t, fy_t)

    # Leyendas HUD del lienzo inferior izquierdo
    pygame.draw.rect(ventana, (4, 4, 8, 240), (20, ALTO - 95, 330, 75))
    pygame.draw.rect(ventana, (34, 211, 238), (20, ALTO - 95, 330, 75), 1)
    ventana.blit(fuente_hud.render("V1. Vector Fuerza Gravitatoria (Fg)", True, (34, 197, 94)), (32, ALTO - 83))
    ventana.blit(fuente_hud.render("V2. Vector Dirección Velocidad (v)", True, (232, 121, 249)), (32, ALTO - 63))

    # INTERFAZ LATERAL (Sidebar)
    pygame.draw.line(ventana, (34, 211, 238), (ANCHO_CANVAS, 0), (ANCHO_CANVAS, ALTO), 2)
    ventana.blit(fuente_titulo.render("CONTROLES DE LA SIMULACIÓN", True, (34, 211, 238)), (X_SIDEBAR, 15))
    pygame.draw.line(ventana, (34, 211, 238), (X_SIDEBAR, 33), (ANCHO - 20, 33), 1)
    ventana.blit(fuente_hud.render("SELECCIÓN DE ASTRO:", True, (161, 161, 170)), (X_SIDEBAR, 146))

    color_borde_pizarra = (34, 211, 238)
    if cuerpoSeleccionado is not None:
        if not animacionActiva and not cuerpoSeleccionado.orbitaCompletada:
            color_borde_pizarra = (239, 68, 68)
        elif cuerpoSeleccionado.orbitaCompletada:
            color_borde_pizarra = (232, 121, 249)

    pygame.draw.rect(ventana, (8, 8, 14), (X_SIDEBAR, 310, ANCHO - X_SIDEBAR - 20, ALTO - 330))
    pygame.draw.rect(ventana, color_borde_pizarra, (X_SIDEBAR, 310, ANCHO - X_SIDEBAR - 20, ALTO - 330), 1)

    y_offset_pizarra = 320
    
    if mensajeAlerta != "":
        fuente_alerta = pygame.font.SysFont(["Arial", "Segoe UI", "sans-serif"], 14, bold=True)
        ventana.blit(fuente_alerta.render(mensajeAlerta, True, (239, 68, 68)), (X_SIDEBAR + 10, y_offset_pizarra))
        y_offset_pizarra += 25

    if cuerpoSeleccionado is None:
        ventana.blit(fuente_titulo.render("Seleccione un astro para comenzar.", True, (161, 161, 170)), (X_SIDEBAR + 10, y_offset_pizarra))
    else:
        # Rendimiento de órbita (Si ya completó 1 revolución)
        if cuerpoSeleccionado.orbitaCompletada:
            pygame.draw.rect(ventana, (20, 10, 30), (X_SIDEBAR + 10, y_offset_pizarra, ANCHO - X_SIDEBAR - 40, 85))
            pygame.draw.rect(ventana, (232, 121, 249), (X_SIDEBAR + 10, y_offset_pizarra, ANCHO - X_SIDEBAR - 40, 85), 1)
            for idx, rep in enumerate(cuerpoSeleccionado.reporteTiempo):
                color_rep = (232, 121, 249) if idx == 0 else (240, 240, 240)
                ventana.blit(fuente_pizarra.render(rep, True, color_rep), (X_SIDEBAR + 20, y_offset_pizarra + 5 + (idx * 18)))
            y_offset_pizarra += 95

    
        ventana.blit(fuente_titulo.render(f"TELEMETRÍA: {cuerpoSeleccionado.nombre.upper()}", True, (255, 255, 255)), (X_SIDEBAR + 10, y_offset_pizarra))
        ventana.blit(fuente_pizarra.render(f" Masa de {cuerpoSeleccionado.nombre}: {cuerpoSeleccionado.masa:.2e} kg", True, (253, 186, 116)), (X_SIDEBAR + 10, y_offset_pizarra + 22))
        ventana.blit(fuente_pizarra.render(f" Masa del Sol (Constante): {CuerpoGravitacional.M_SOL:.2e} kg", True, (254, 240, 138)), (X_SIDEBAR + 10, y_offset_pizarra + 42))
        
        fg_mod = math.sqrt(fx_t**2 + fy_t**2)
        v_mod = math.sqrt(cuerpoSeleccionado.vx**2 + cuerpoSeleccionado.vy**2)
        a_mod = math.sqrt(cuerpoSeleccionado.ax**2 + cuerpoSeleccionado.ay**2)
        tTeoricoS = cuerpoSeleccionado.calcularPeriodoTeorico()

        # PIZARRA 1: GRAVITACIÓN (Renderizado dinámico si se hace clic para ver detalles)
        rect_box1.y = y_offset_pizarra + 75
        pygame.draw.rect(ventana, (18, 24, 38) if detalleFormula == 1 else (10, 12, 18), rect_box1)
        pygame.draw.rect(ventana, (52, 211, 153) if detalleFormula == 1 else (63, 63, 70), rect_box1, 1)
        if detalleFormula == 1:
            ventana.blit(fuente_titulo.render("DESARROLLO MATEMÁTICO: LEY DE GRAVITACIÓN", True, (52, 211, 153)), (rect_box1.x + 12, rect_box1.y + 8))
            pygame.draw.line(ventana, (52, 211, 153), (rect_box1.x + 12, rect_box1.y + 26), (rect_box1.right - 12, rect_box1.y + 26), 1)
            ventana.blit(fuente_pizarra.render(f" Fg = G * (m1 * m2) / r²", True, (255, 255, 255)), (rect_box1.x + 15, rect_box1.y + 32))
            ventana.blit(fuente_pizarra.render(f"    = 6.674e-11 * ({cuerpoSeleccionado.masa:.2e} * {centroAtractor.masa:.2e}) / ({dist_t:.3e})²", True, (161, 161, 170)), (rect_box1.x + 15, rect_box1.y + 54))
            ventana.blit(fuente_pizarra.render(f" Fg = {fg_mod:.5e} Newtons  [Evaluado]", True, (34, 197, 94)), (rect_box1.x + 15, rect_box1.y + 78))
            ventana.blit(fuente_hud.render("Ocultar desarrollo", True, (113, 113, 122)), (rect_box1.right - 140, rect_box1.bottom - 20))
        else:
            ventana.blit(fuente_titulo.render("1. LEY DE GRAVITACIÓN UNIVERSAL", True, (141, 162, 182)), (rect_box1.x + 15, rect_box1.y + 15))
            ventana.blit(fuente_pizarra.render(f" Formula:  Fg = G·(m1·m2)/r²", True, (212, 212, 216)), (rect_box1.x + 15, rect_box1.y + 42))
            ventana.blit(fuente_pizarra.render(f" Fuerza:   ||Fg|| = {fg_mod:.4e} N", True, (34, 197, 94)), (rect_box1.x + 15, rect_box1.y + 66))
            ventana.blit(fuente_hud.render("Clic para ver el desarrollo", True, (113, 113, 122)), (rect_box1.x + 15, rect_box1.y + 104))

        # PIZARRA 2: NEWTON
        rect_box2.y = rect_box1.bottom + 12
        pygame.draw.rect(ventana, (28, 22, 38) if detalleFormula == 2 else (10, 12, 18), rect_box2)
        pygame.draw.rect(ventana, (239, 68, 68) if detalleFormula == 2 else (63, 63, 70), rect_box2, 1)
        if detalleFormula == 2:
            ventana.blit(fuente_titulo.render("DESARROLLO MATEMÁTICO: DINÁMICA VECTORIAL", True, (248, 113, 113)), (rect_box2.x + 12, rect_box2.y + 8))
            pygame.draw.line(ventana, (248, 113, 113), (rect_box2.x + 12, rect_box2.y + 26), (rect_box2.right - 12, rect_box2.y + 26), 1)
            ventana.blit(fuente_pizarra.render(f" Vector Fuerza Neta:  F = m * a  ➔  a = F / m", True, (255, 255, 255)), (rect_box2.x + 15, rect_box2.y + 32))
            ventana.blit(fuente_pizarra.render(f" Componentes:  ax = {cuerpoSeleccionado.ax:.3e} m/s²", True, (161, 161, 170)), (rect_box2.x + 15, rect_box2.y + 54))
            ventana.blit(fuente_pizarra.render(f"               ay = {cuerpoSeleccionado.ay:.3e} m/s²", True, (161, 161, 170)), (rect_box2.x + 15, rect_box2.y + 74))
            ventana.blit(fuente_pizarra.render(f" Magnitud:     ||a|| = {a_mod:.5e} m/s²", True, (239, 68, 68)), (rect_box2.x + 15, rect_box2.y + 96))
        else:
            ventana.blit(fuente_titulo.render("2. SEGUNDA LEY DE NEWTON (Vector a)", True, (141, 162, 182)), (rect_box2.x + 15, rect_box2.y + 15))
            ventana.blit(fuente_pizarra.render(f" Formula:  a = F_neta / m_astro", True, (212, 212, 216)), (rect_box2.x + 15, rect_box2.y + 42))
            ventana.blit(fuente_pizarra.render(f" Acel:     ||a|| = {a_mod:.4e} m/s²", True, (239, 68, 68)), (rect_box2.x + 15, rect_box2.y + 66))
            ventana.blit(fuente_hud.render("Clic para ver el desarrollo", True, (113, 113, 122)), (rect_box2.x + 15, rect_box2.y + 104))

        # PIZARRA 3: KEPLER
        rect_box3.y = rect_box2.bottom + 12
        pygame.draw.rect(ventana, (38, 32, 24) if detalleFormula == 3 else (10, 12, 18), rect_box3)
        pygame.draw.rect(ventana, (234, 179, 8) if detalleFormula == 3 else (63, 63, 70), rect_box3, 1)
        if cuerpoSeleccionado.nombre != "Sol":
            if detalleFormula == 3:
                ventana.blit(fuente_titulo.render("RESOLUCIÓN GEOMÉTRICA: TERCERA LEY DE KEPLER", True, (234, 179, 8)), (rect_box3.x + 12, rect_box3.y + 8))
                pygame.draw.line(ventana, (234, 179, 8), (rect_box3.x + 12, rect_box3.y + 26), (rect_box3.right - 12, rect_box3.y + 26), 1)
                ventana.blit(fuente_pizarra.render(f" T = 2π * √[ r³ / (G * M_centro) ]", True, (255, 255, 255)), (rect_box3.x + 15, rect_box3.y + 32))
                m_foco = 5.972e24 if cuerpoSeleccionado.nombre == "Luna" else CuerpoGravitacional.M_SOL
                ventana.blit(fuente_pizarra.render(f"   = 2π * √[ ({dist_t:.3e})³ / {CuerpoGravitacional.G * m_foco:.3e} ]", True, (161, 161, 170)), (rect_box3.x + 15, rect_box3.y + 54))
                ventana.blit(fuente_pizarra.render(f" Período:  T = {tTeoricoS:.4e} segundos", True, (234, 179, 8)), (rect_box3.x + 15, rect_box3.y + 76))
                ventana.blit(fuente_pizarra.render(f"           T = {tTeoricoS / (3600*24):.2f} días de órbita", True, (250, 204, 21)), (rect_box3.x + 15, rect_box3.y + 96))
            else:
                ventana.blit(fuente_titulo.render("3. PERÍODO REVOLUCIÓN (3ra Ley de Kepler)", True, (141, 162, 182)), (rect_box3.x + 15, rect_box3.y + 15))
                ventana.blit(fuente_pizarra.render(f" Formula:  T = 2π·√(r³/GM)", True, (212, 212, 216)), (rect_box3.x + 15, rect_box3.y + 42))
                ventana.blit(fuente_pizarra.render(f" Periodo:  T_teor = {tTeoricoS:.4e} s", True, (234, 179, 8)), (rect_box3.x + 15, rect_box3.y + 66))
                ventana.blit(fuente_hud.render("Clic para ver el desarrollo", True, (113, 113, 122)), (rect_box3.x + 15, rect_box3.y + 104))
        else:
            ventana.blit(fuente_titulo.render("3. CENTRO DE MASA CENTRAL (Foco Inercial)", True, (113, 113, 122)), (rect_box3.x + 15, rect_box3.y + 50))

        # FOOTER GENERAL
        y_footer = rect_box3.bottom + 14
        ventana.blit(fuente_titulo.render("4. INFORMACIÓN FÍSICA", True, (141, 162, 182)), (X_SIDEBAR + 10, y_footer))
        ventana.blit(fuente_pizarra.render(f" Velocidad Tangencial: {v_mod / 1000:.2f} km/s [Magenta]", True, (232, 121, 249)), (X_SIDEBAR + 10, y_footer + 24))
        ventana.blit(fuente_hud.render(f" Radio al foco (r):     {dist_t / CuerpoGravitacional.UA:.4f} UA", True, (161, 161, 170)), (X_SIDEBAR + 10, y_footer + 44))
        
        estadoMotor = "Simulación en ejecución" if animacionActiva else ("ÓRBITA COMPLETA" if cuerpoSeleccionado.orbitaCompletada else "MOTOR PAUSADO")
        ventana.blit(fuente_pizarra.render(f" Estado de la simulación: {estadoMotor}", True, (34, 211, 238) if animacionActiva else (239, 68, 68)), (X_SIDEBAR + 10, y_footer + 68))

    manager.draw_ui(ventana)
    pygame.display.flip()

pygame.quit()
sys.exit()