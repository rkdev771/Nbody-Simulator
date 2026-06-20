import pygame # type: ignore
import sys
import models
import planet_spawner
import math
'''pygame initialization and setup code.'''
pygame.init()
pygame.display.set_caption("Physics Engine HUD Test")
SCREEN_WIDTH = 1000
SCREEN_HEIGHT = 800
screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))

# None uses the default Pygame system font. 24 is the font size.
hud_font = pygame.font.SysFont(None, 24)

pygame.key.set_repeat(200, 50) # pygame.key.set_repeat(delay, interval)

# Engine Variables
clock = pygame.time.Clock()
max_fps = 60
running = True
time_scale = 1.0  # Start with normal speed
show_hover_tooltip = False  # Toggle for hover tooltip display
TRAIL_MAX_LENGTH = 400 # Number of points to keep in each orbital trail

# Camera Variables
zoom_scale = 1.0
camera_x = 0.0
camera_y = 0.0
is_dragging = False

def get_hovered_body(bodies_list, mouse_pos, zoom_scale, camera_x, camera_y):
    """Check if the mouse is hovering over any body in screen space and return it."""
    for body in bodies_list:
        # Convert body position to screen coordinates
        screen_x = (body.x * zoom_scale) + camera_x
        screen_y = (body.y * zoom_scale) + camera_y

        # Calculate distance from mouse to visual body center
        dx = mouse_pos[0] - screen_x
        dy = mouse_pos[1] - screen_y
        distance = (dx**2 + dy**2)**0.5
        
        # Use a hit radius larger than visual radius for easier hovering/clicking
        hit_radius = max(15, body.radius * zoom_scale + 10)
        
        if distance <= hit_radius:
            return body
    return None

def get_body_stats_lines(body):
    """Return a list of strings with the body's stats for display."""
    return [
        f"Name: {body.name}",
        f"Position: ({body.x:.1f}, {body.y:.1f})",
        f"Speed: {(body.vx**2 + body.vy**2)**0.5:.2f}",
        f"Mass: {body.mass}"
    ]

def render_body_tooltip(screen, font, body, mouse_pos):
    """Render a tooltip with body stats near the mouse."""
    # Create the tooltip text
    tooltip_lines = get_body_stats_lines(body)
    
    # Render each line
    tooltip_surfaces = [font.render(line, True, (255, 255, 255)) for line in tooltip_lines]
    
    # Calculate tooltip dimensions
    tooltip_width = max(surface.get_width() for surface in tooltip_surfaces) + 10
    tooltip_height = sum(surface.get_height() for surface in tooltip_surfaces) + 10
    
    # Position tooltip near mouse (offset to avoid covering the body)
    tooltip_x = mouse_pos[0] + 15
    tooltip_y = mouse_pos[1] + 15
    
    # Keep tooltip on screen
    if tooltip_x + tooltip_width > SCREEN_WIDTH:
        tooltip_x = mouse_pos[0] - tooltip_width - 15
    if tooltip_y + tooltip_height > SCREEN_HEIGHT:
        tooltip_y = mouse_pos[1] - tooltip_height - 15
    
    # Draw tooltip background
    tooltip_rect = pygame.Rect(tooltip_x, tooltip_y, tooltip_width, tooltip_height)
    pygame.draw.rect(screen, (30, 30, 30), tooltip_rect)  # Dark background
    pygame.draw.rect(screen, (255, 255, 100), tooltip_rect, 2)  # Yellow border
    
    # Draw tooltip text
    y_offset = 5
    for surface in tooltip_surfaces:
        screen.blit(surface, (tooltip_x + 5, tooltip_y + y_offset))
        y_offset += surface.get_height()

def render_all_body_stats(screen, font, bodies_list):
    """Render stats for all bodies in a list on the right side of screen."""
    y_offset = 20
    for body in bodies_list:
        stats_lines = get_body_stats_lines(body)
        
        # Render each line
        stats_surfaces = [font.render(line, True, (255, 255, 255)) for line in stats_lines]
        
        # Calculate box dimensions
        box_width = max(surface.get_width() for surface in stats_surfaces) + 10
        box_height = sum(surface.get_height() for surface in stats_surfaces) + 10
        
        # Position on right side of screen
        box_x = SCREEN_WIDTH - box_width - 20
        box_y = y_offset
        
        # Draw box background
        box_rect = pygame.Rect(box_x, box_y, box_width, box_height)
        pygame.draw.rect(screen, (30, 30, 30), box_rect)  # Dark background
        pygame.draw.rect(screen, (255, 100, 100), box_rect, 2)  # Red border for all stats
        
        # Draw stats text
        text_y = box_y + 5
        for surface in stats_surfaces:
            screen.blit(surface, (box_x + 5, text_y))
            text_y += surface.get_height()
        
        y_offset += box_height + 10


def showHud(fps, time_scale, planet_count):  
    """Renders the HUD text on the screen."""
    hud_lines = [
        f"FPS: {fps:.2f}",
        f"Time Scale: {time_scale}x",
        f"Planet Count: {planet_count}",
    ]
    
    i = 0
    for line in hud_lines:
        text_surface = hud_font.render(line, True, (255, 255, 255))  # White color
        screen.blit(text_surface, (10, 10 + i * 20))  # Position each line with some spacing
        i += 1
def add_rand_planet(screen_x, screen_y):
    """Adds a new planet with random properties to the simulation at world coordinates."""
    import random
    # ensures planets are spawned at correct location regardless of camera position and zoom level
    world_x = (screen_x - camera_x) / zoom_scale
    world_y = (screen_y - camera_y) / zoom_scale
    
    vx = random.uniform(-100, 100)
    vy = random.uniform(-100, 100)
    mass = random.uniform(5, 50000)  # Mass between 5 and 50000
    color = (random.randint(50, 255), random.randint(50, 255), random.randint(50, 255))  # Random bright color
    name = f"Planet{len(bodies_list) + 1}"
    
    new_planet = models.Body(x=world_x, y=world_y, vx=vx, vy=vy, name=name, mass=mass, color=color)
    bodies_list.append(new_planet)
def add_planet(x, y, vx, vy, mass):
    """Adds a new planet with specified properties to the simulation."""
    color = (255, 255, 255)  # Default white color for new planets
    name = f"Planet{len(bodies_list) + 1}"
    
    new_planet = models.Body(x=x, y=y, vx=vx, vy=vy, name=f"custom{len(bodies_list) + 1}", mass=mass, color=color)
    bodies_list.append(new_planet)

#Showcase systems
solar_system = [
    # Central Star: Mass 100,000
    models.Body(x=400, y=300, vx=0, vy=0, name="Sol", mass=100000, color="yellow"),
    
    # Planet 1 (Inner Rocky): r = 100. v = sqrt(10 * 100000 / 100) = 100
    models.Body(x=400, y=200, vx=100, vy=0, name="Planet 1", mass=50, color="red"),
    
    # Planet 2 (Habitable Zone): r = 250. v = sqrt(10 * 100000 / 250) = 63.24
    models.Body(x=650, y=300, vx=0, vy=63.24, name="Planet 2", mass=100, color="blue"),
    
    # Planet 3 (Gas Giant): r = 400. v = sqrt(10 * 100000 / 400) = 50
    models.Body(x=400, y=700, vx=-50, vy=0, name="Planet 3", mass=800, color="orange"),
    
    # Planet 4 (Ice Giant): r = 600. v = sqrt(10 * 100000 / 600) = 40.82
    models.Body(x=-200, y=300, vx=0, vy=-40.82, name="Planet 4", mass=200, color="lightblue")
]
binary_system = [
    # Star 1: 100px left of center (x=300). Moves DOWN.
    models.Body(x=300, y=300, vx=0, vy=35.35, name="Binary A", mass=50000, color="orange"),
    
    # Star 2: 100px right of center (x=500). Moves UP.
    models.Body(x=500, y=300, vx=0, vy=-35.35, name="Binary B", mass=50000, color="yellow"),
    
    # Circumbinary Planet: Orbits far enough away (r=500) that the two stars feel like one 100k mass star.
    # v = sqrt(10 * 100000 / 500) = 44.72
    models.Body(x=400, y=-200, vx=44.72, vy=0, name="Tatooine", mass=50, color="tan")
]
three_body_system = [
    # Central Star
    models.Body(x=400, y=300, vx=0, vy=0, name="Star", mass=100000, color="yellow"),
    
    # Planet (r=300 from Star)
    models.Body(x=400, y=0, vx=57.74, vy=0, name="Gas Giant", mass=2000, color="green"),
    
    # Moon (r=40 from Planet)
    # Absolute X = 400, Absolute Y = -40
    # Absolute VX = Planet VX (57.74) + Local Orbit VX (22.36) = 80.1
    models.Body(x=400, y=-40, vx=80.1, vy=0, name="Moon", mass=10, color="gray")
]
galaxy_system = [
    # Supermassive Black Hole (Mass: 1 Million)
    models.Body(x=400, y=300, vx=0, vy=0, name="Sagittarius A*", mass=1000000, color="purple"),
    
    # --- Solar System 1 (Left Side) ---
    # Star 1: r=1500, v = sqrt(10 * 1M / 1500) = 81.65
    models.Body(x=-1100, y=300, vx=0, vy=81.65, name="Alpha Centauri", mass=20000, color="yellow"),
    
    # Planet 1: local r=100 from Star 1. local v = sqrt(10 * 20000 / 100) = 44.72
    # Absolute pos = (-1100, 200). Absolute VX = 44.72, Absolute VY = Star's VY (81.65)
    models.Body(x=-1100, y=200, vx=44.72, vy=81.65, name="Proxima b", mass=100, color="blue"),

    # --- Solar System 2 (Right Side) ---
    # Star 2: r=2000, v = sqrt(10 * 1M / 2000) = 70.71 (Retrograde)
    models.Body(x=2400, y=300, vx=0, vy=-70.71, name="Sirius", mass=30000, color="white"),
    
    # Planet 2: local r=150 from Star 2. local v = sqrt(10 * 30000 / 150) = 44.72
    # Absolute pos = (2400, 450). Absolute VX = -44.72, Absolute VY = Star's VY (-70.71)
    models.Body(x=2400, y=450, vx=-44.72, vy=-70.71, name="Sirius b", mass=200, color="cyan")
]
simple_system = [

    # 1. The Central Star (Massive, stationary)
    models.Body(x=400, y=300, vx=0, vy=0, name="Star", mass=100000, color="yellow"),
    
    # 2. Inner Planet (Distance = 100 pixels above star)
    # v = sqrt((10 * 100000) / 100) = sqrt(10000) = 100
    models.Body(x=400, y=200, vx=100, vy=0, name="Planet2", mass=10, color="blue"),
    
    # 3. Outer Planet (Distance = 250 pixels below star)
    # v = sqrt((10 * 100000) / 250) = sqrt(4000) = ~63.2
    # We use a negative vx (-63.2) so it orbits clockwise since it's below the star
    models.Body(x=400, y=550, vx=-63.2, vy=0, name="Planet3", mass=20, color="green")
]
galaxy_simulation = [
    # =========================================================================
    # THE GALACTIC CORE
    # =========================================================================
    models.Body(x=400, y=300, vx=0, vy=0, name="Black Hole", mass=1000000, color="purple"),

    # =========================================================================
    # SOLAR SYSTEM 1 (Left Ring) - 2 Planets
    # Distance to BH: 2000 | Galactic Speed: 70.71 (Moving DOWN)
    # =========================================================================
    models.Body(x=-1600, y=300, vx=0, vy=70.71, name="Star 1", mass=30000, color="yellow"),
    
    # P1 (Inner): local r=100, local v=54.77 | Abs VY = 70.71 + 54.77 = 125.48
    models.Body(x=-1700, y=300, vx=0, vy=125.48, name="S1-P1", mass=100, color="red"),
    
    # P2 (Outer): local r=200, local v=38.73 | Abs VY = 70.71 - 38.73 = 31.98 (Retrograde)
    models.Body(x=-1400, y=300, vx=0, vy=31.98, name="S1-P2", mass=200, color="orange"),

    # =========================================================================
    # SOLAR SYSTEM 2 (Top Ring) - 3 Planets
    # Distance to BH: 3000 | Galactic Speed: -57.74 (Moving LEFT)
    # =========================================================================
    models.Body(x=400, y=-2700, vx=-57.74, vy=0, name="Star 2", mass=40000, color="white"),
    
    # P1: local r=100, local v=63.24 | Abs VX = -57.74 - 63.24 = -120.98
    models.Body(x=400, y=-2800, vx=-120.98, vy=0, name="S2-P1", mass=80, color="cyan"),
    
    # P2: local r=200, local v=44.72 | Abs VX = -57.74 + 44.72 = -13.02
    models.Body(x=400, y=-2500, vx=-13.02, vy=0, name="S2-P2", mass=150, color="blue"),
    
    # P3: local r=300, local v=36.51 | Abs VX = -57.74 - 36.51 = -94.25
    models.Body(x=400, y=-3000, vx=-94.25, vy=0, name="S2-P3", mass=300, color="gray"),

    # =========================================================================
    # SOLAR SYSTEM 3 (Right Ring) - 5 Planets
    # Distance to BH: 4000 | Galactic Speed: -50.00 (Moving UP)
    # =========================================================================
    models.Body(x=4400, y=300, vx=0, vy=-50.00, name="Star 3", mass=50000, color="orange"),
    
    # P1: local r=80, local v=79.06 | Abs VY = -50 - 79.06 = -129.06
    models.Body(x=4480, y=300, vx=0, vy=-129.06, name="S3-P1", mass=50, color="red"),
    
    # P2: local r=150, local v=57.74 | Abs VY = -50 + 57.74 = 7.74
    models.Body(x=4250, y=300, vx=0, vy=7.74, name="S3-P2", mass=100, color="tan"),
    
    # P3: local r=250, local v=44.72 | Abs VY = -50 - 44.72 = -94.72
    models.Body(x=4650, y=300, vx=0, vy=-94.72, name="S3-P3", mass=200, color="brown"),
    
    # P4: local r=350, local v=37.80 | Abs VY = -50 + 37.80 = -12.20
    models.Body(x=4050, y=300, vx=0, vy=-12.20, name="S3-P4", mass=400, color="green"),
    
    # P5: local r=450, local v=33.33 | Abs VY = -50 - 33.33 = -83.33
    models.Body(x=4850, y=300, vx=0, vy=-83.33, name="S3-P5", mass=300, color="lightblue"),

    # =========================================================================
    # SOLAR SYSTEM 4 (Bottom Ring) - 4 Planets
    # Distance to BH: 5000 | Galactic Speed: 44.72 (Moving RIGHT)
    # =========================================================================
    models.Body(x=400, y=5300, vx=44.72, vy=0, name="Star 4", mass=60000, color="yellow"),
    
    # P1: local r=150, local v=63.24 | Abs VX = 44.72 + 63.24 = 107.96
    models.Body(x=400, y=5450, vx=107.96, vy=0, name="S4-P1", mass=120, color="pink"),
    
    # P2: local r=250, local v=48.99 | Abs VX = 44.72 - 48.99 = -4.27
    models.Body(x=400, y=5050, vx=-4.27, vy=0, name="S4-P2", mass=250, color="teal"),
    
    # P3: local r=350, local v=41.40 | Abs VX = 44.72 + 41.40 = 86.12
    models.Body(x=400, y=5650, vx=86.12, vy=0, name="S4-P3", mass=350, color="magenta"),
    
    # P4: local r=500, local v=34.64 | Abs VX = 44.72 - 34.64 = 10.08
    models.Body(x=400, y=4800, vx=10.08, vy=0, name="S4-P4", mass=500, color="blue")
]
#Ultimate stress test true galaxy simulation with 1000 planets orbiting a supermassive black hole. Warning: may be very slow on less powerful machines!
stress_test_system = [models.Body(x=400, y=300, vx=0, vy=0, name="SMBH", mass=10000000, color="purple")]
for i in range(100):
    import random
    r = random.uniform(50, 2000)  # Distance from the center
    angle = random.uniform(0, 2 * math.pi)
    x = 400 + r * math.cos(angle)
    y = 300 + r * math.sin(angle)
    v = math.sqrt(10 * 1000000 / r)  # Circular orbit velocity
    vx = -v * math.sin(angle)  # Perpendicular to radius for circular orbit
    vy = v * math.cos(angle)
    mass = random.uniform(5, 50000)
    color = (random.randint(50, 255), random.randint(50, 255), random.randint(50, 255))
    stress_test_system.append(models.Body(x=x, y=y, vx=vx, vy=vy, name=f"Star{i}", mass=mass, color=color))
bodies_list = galaxy_simulation.copy()  # Start with the galaxy simulation, but you can switch to any of the others for testing

# Main loop
while running:
    '''event handling'''
    for event in pygame.event.get():
        #quit event
        if event.type == pygame.QUIT:
            running = False
        #ALL KEYBOARD AND MOUSE INPUT HANDLING
        
        # PRIORITY 1: Process spawner events first (Shift tracking, slingshot, mass selection)
        if event.type in (pygame.KEYDOWN, pygame.KEYUP, pygame.MOUSEWHEEL, pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
            zoom_scale = planet_spawner.handle_spawner_events(event, zoom_scale, camera_x, camera_y, add_planet)
        
        # PRIORITY 2: Handle other input only if spawner didn't consume it
        if event.type == pygame.KEYDOWN:
            # Toggle hover tooltip with 'I'
            if event.key == pygame.K_i:
                show_hover_tooltip = not show_hover_tooltip
            # Body removal with Backspace
            elif event.key == pygame.K_BACKSPACE:  # Press Backspace to remove the last planet
                if bodies_list:
                    bodies_list.pop()
            elif event.key == pygame.K_DELETE: #clear all bodies
                bodies_list.clear()
            # Add new random planet with 'P'
            elif event.key == pygame.K_p:  # Press 'P' to add a new planet
                add_rand_planet(*pygame.mouse.get_pos())
            # Adjust time scale with UP/DOWN arrows
            elif event.key == pygame.K_UP:
                time_scale += 0.5 
                print(f"Current Speed: {time_scale}x")
            elif event.key == pygame.K_DOWN:
                time_scale = max(0.0, time_scale - 0.5)  # prevent negative time scale
                print(f"Current Speed: {time_scale}x")
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 3:  # Right click to remove a planet under the cursor
                hovered_body = get_hovered_body(bodies_list, pygame.mouse.get_pos(), zoom_scale, camera_x, camera_y)
                if hovered_body:
                    bodies_list.remove(hovered_body)
            elif event.button == 1 and not planet_spawner.is_slingshotting:  # Left click for camera drag only if NOT slingshot
                is_dragging = True
        elif event.type == pygame.MOUSEBUTTONUP:
            if event.button == 1:  # Left click stops dragging
                is_dragging = False
        elif event.type == pygame.MOUSEMOTION:
            if is_dragging and not planet_spawner.is_slingshotting:
                # Move the camera opposite to mouse movement for a dragging effect
                camera_x += event.rel[0]
                camera_y += event.rel[1]
                print(f"Camera Position: ({camera_x:.2f}, {camera_y:.2f})")
    
    raw_dt = clock.tick(max_fps) / 1000.0
    
    sim_dt = max(0.001, min(raw_dt, 0.1)) * time_scale #clamps delta time <=100ms and >=1ms to prevent instability and applies time scale
    
    '''update physics'''
    for current_body in bodies_list:
        for other_body in bodies_list:
            if current_body != other_body:
                current_body.apply_gravity(other_body, sim_dt)
    for body in bodies_list:
        body.update_position(sim_dt)
        body.trail.append((body.x, body.y))
        if len(body.trail) > TRAIL_MAX_LENGTH:
            body.trail.pop(0)

    '''RENDERING CODE'''
    screen.fill("black") # Clear screen with black
    
    for body in bodies_list:
        # Draw the stored orbital trail first, using world-space points transformed to screen coordinates.
        if len(body.trail) >= 2:
            screen_trail = [
                (int(x * zoom_scale + camera_x), int(y * zoom_scale + camera_y))
                for x, y in body.trail
            ]
            pygame.draw.lines(screen, body.color, False, screen_trail, max(1, int(1 * zoom_scale)))

        # Scale the visual radius slightly based on mass so bigger objects look bigger
        # (Using a minimum radius of 3 so tiny masses are still visible)

        screen_x = int((body.x * zoom_scale) + camera_x)
        screen_y = int((body.y * zoom_scale) + camera_y)
        pygame.draw.circle(screen, body.color, (screen_x, screen_y), body.radius * zoom_scale)
    showHud(clock.get_fps(), time_scale, len(bodies_list)) # Render the HUD with current values
    planet_spawner.render_spawner_hud(screen, hud_font)
    planet_spawner.render_slingshot_visuals(screen, zoom_scale, camera_x, camera_y, hud_font)
    
    # Render hover tooltip if enabled
    if show_hover_tooltip:
        mouse_pos = pygame.mouse.get_pos()
        hovered_body = get_hovered_body(bodies_list, mouse_pos, zoom_scale, camera_x, camera_y)
        if hovered_body:
            render_body_tooltip(screen, hud_font, hovered_body, mouse_pos)
   
      
    pygame.display.flip()

pygame.quit()
