"""
╔════════════════════════════════════════════════════════════════════════════════╗
║          ISOLATED PYGAME PLANET SPAWNER TOOL - SHIFT-GATED IMPLEMENTATION      ║
╚════════════════════════════════════════════════════════════════════════════════╝

PROJECT GOAL:
─────────────────────────────────────────────────────────────────────────────────
Provide an isolated, well-documented planet creation system where:
1. The ENTIRE spawner workflow is gated behind the Shift key
2. Normal camera controls (left-click drag panning) work independently when Shift
   is NOT held
3. A "slingshot" UI tool lets players drag-to-aim planet velocities while viewing
   real-time trajectory previews and telemetry

DESIGN PRINCIPLES:
─────────────────────────────────────────────────────────────────────────────────

┌─ SEPARATION OF CONCERNS ────────────────────────────────────────────────────┐
│ The spawner system does NOT intercept left-click events by default. Instead,│
│ it only activates when is_shifting=True (Shift key continuously tracked).  │
│ This allows main.py to maintain normal camera panning without spawner      │
│ interference. The spawner "opts in" to handle events only when needed.     │
└─────────────────────────────────────────────────────────────────────────────┘

┌─ COORDINATE SYSTEM TRANSLATION ─────────────────────────────────────────────┐
│ The physics simulation operates in WORLD COORDINATES (e.g., a planet at    │
│ x=400, y=300). The renderer uses SCREEN COORDINATES (pixels on the display)│
│ with a camera system that applies pan (offset) and zoom (scale).           │
│                                                                             │
│ Conversion formulas:                                                        │
│   screen = (world * zoom_scale) + pan_offset                              │
│   world = (screen - pan_offset) / zoom_scale                              │
│                                                                             │
│ Why this matters: When user clicks at screen pixel (200, 150), we must    │
│ convert to world coordinates to know where to spawn the planet. During     │
│ rendering, we reverse the calculation to display the planet at the correct │
│ screen position.                                                            │
└─────────────────────────────────────────────────────────────────────────────┘

┌─ INVERTED SLINGSHOT PHYSICS ────────────────────────────────────────────────┐
│ The "slingshot" mechanic mirrors a real slingshot: you pull BACK to fire  │
│ the projectile FORWARD. In our UI:                                         │
│                                                                             │
│   User drags cursor DOWN-RIGHT    →  Planet gets velocity UP-LEFT         │
│   User drags cursor UP-LEFT        →  Planet gets velocity DOWN-RIGHT     │
│                                                                             │
│ Implementation:                                                             │
│   dx = current_world_x - sling_start_x  (drag vector)                     │
│   vx = -dx * 0.5                        (INVERTED + scaled)               │
│                                                                             │
│ The 0.5 scale factor controls response sensitivity. Adjust this to make   │
│ planets faster or slower based on drag distance.                           │
└─────────────────────────────────────────────────────────────────────────────┘

┌─ EVENT FLOW DIAGRAM ────────────────────────────────────────────────────────┐
│                                                                             │
│   pygame event → handle_spawner_events()                                  │
│                         ↓                                                  │
│   ┌─ is Shift pressed/released?                                           │
│   │  └─ YES: Update is_shifting flag                                      │
│   │                                                                        │
│   ├─ is MOUSEWHEEL?                                                       │
│   │  ├─ Shift held? → Adjust custom_mass (Shift+Scroll)                 │
│   │  └─ No Shift?   → Adjust zoom_scale (camera zoom)                   │
│   │                                                                        │
│   ├─ is MOUSEBUTTONDOWN (left click)?                                    │
│   │  ├─ Shift held? → Start slingshot (set is_slingshotting=True)        │
│   │  └─ No Shift?   → (ignore, main.py handles camera drag)             │
│   │                                                                        │
│   └─ is MOUSEBUTTONUP (left release)?                                    │
│      ├─ Actively slingshotting? → Calculate velocity & spawn planet      │
│      └─ Not slingshotting?     → (ignore, main.py handles drag end)      │
│                                                                             │
└─────────────────────────────────────────────────────────────────────────────┘

RENDERING OVERVIEW:
─────────────────────────────────────────────────────────────────────────────
• render_spawner_hud(): Always visible. Shows current mass preset.
• render_slingshot_visuals(): Only visible when is_slingshotting=True.
  - Ghost planet circle at drag anchor
  - Inverted trajectory arrow
  - Telemetry box (mass, velocity components, speed)

KEYBOARD INPUT:
─────────────────────────────────────────────────────────────────────────────
• Shift (Left or Right):
  - While held: Spawner mode active
  - Continuous tracking (KEYDOWN/KEYUP) to gate all tool behavior
• Left Mouse Click/Drag:
  - Only triggers slingshot if Shift is held (is_shifting=True)
  - Otherwise, camera panning handles it
• Scroll Wheel:
  - Shift held: Adjust mass preset (±10 per tick)
  - No Shift: Adjust zoom (×1.1 or ÷1.1)

"""

import pygame # type: ignore
import math


# ============================================================================
# STATE VARIABLES
# ============================================================================

custom_mass = 100.0          # Current selected mass for new planets
is_slingshotting = False     # Whether currently dragging slingshot
sling_start_x = 0.0          # World-space anchor X for slingshot origin
sling_start_y = 0.0          # World-space anchor Y for slingshot origin

is_shifting = False          # Track if Shift key is currently held down


# ============================================================================
# EVENT HANDLING
# ============================================================================

def handle_spawner_events(event, zoom_scale, pan_x, pan_y, add_planet_callback):
    global custom_mass, is_slingshotting, sling_start_x, sling_start_y, is_shifting
    
    # ───────────────────────────────────────────────────────────────────────────────────
    # KEYBOARD STATE TRACKING: Update is_shifting flag based on Shift key press/release
    # ───────────────────────────────────────────────────────────────────────────────────
    # This continuous tracking allows us to gate the entire spawner system behind Shift.
    
    if event.type == pygame.KEYDOWN:
        # User pressed a Shift key (left or right variant)
        if event.key in (pygame.K_LSHIFT, pygame.K_RSHIFT):
            is_shifting = True
            print(f"[SPAWNER] Shift held - spawner mode ACTIVE")
        
        # Arrow keys while Shift is held to multiply/divide mass by 10
        elif is_shifting:
            if event.key == pygame.K_RIGHT:  # Right arrow = multiply by 10
                custom_mass = min(10000000.0, custom_mass * 10.0) # Cap at 10 million to prevent overflow
                print(f"[SPAWNER] Mass multiplied by 10: {custom_mass:.1f}")
            elif event.key == pygame.K_LEFT:  # Left arrow = divide by 10
                custom_mass = max(0.1, custom_mass / 10.0)  # Floor at 0.1
                print(f"[SPAWNER] Mass divided by 10: {custom_mass:.1f}")
    
    elif event.type == pygame.KEYUP:
        # User released a Shift key
        if event.key in (pygame.K_LSHIFT, pygame.K_RSHIFT):
            is_shifting = False
            print(f"[SPAWNER] Shift released - spawner mode INACTIVE")
    
    # ───────────────────────────────────────────────────────────────────────────────────
    # SCROLL WHEEL BEHAVIOR: Conditional mass vs. zoom adjustment
    # ───────────────────────────────────────────────────────────────────────────────────
    # - If Shift IS held: Scroll adjusts custom_mass (the preset for planet creation).
    #   Users can fine-tune mass while holding Shift without touching spawner logic.
    # - If Shift is NOT held: Scroll adjusts zoom_scale (camera zoom). Normal camera
    #   control flow. The spawner doesn't interfere.
    
    elif event.type == pygame.MOUSEWHEEL:
        if is_shifting:
            # ───────────────────────────────────────────────────────────────────────────
            # MASS SELECTION MODE: User scrolls while Shift is held
            # ───────────────────────────────────────────────────────────────────────────
            # Increase/decrease the custom_mass variable in 10-unit increments.
            # This mass will be applied to the next planet spawned via slingshot.
            
            if event.y > 0:  # Scroll UP = increase mass
                custom_mass += 10.0
                print(f"[SPAWNER] Mass increased: {custom_mass:.1f}")
            elif event.y < 0:  # Scroll DOWN = decrease mass
                custom_mass = max(1.0, custom_mass - 10.0)  # Floor at 1.0
                print(f"[SPAWNER] Mass decreased: {custom_mass:.1f}")
    
        
        else:
            # ───────────────────────────────────────────────────────────────────────────
            # CAMERA ZOOM MODE: User scrolls without Shift
            # ───────────────────────────────────────────────────────────────────────────
            # Modify zoom_scale. Positive scroll (up) increases zoom (1.1x multiplier).
            # Negative scroll (down) decreases zoom (divide by 1.1).
            # Clamp to [0.1, 5.0] to prevent extreme zoom levels.
            
            if event.y > 0:  # Scroll UP = zoom IN
                zoom_scale *= 1.1
            elif event.y < 0:  # Scroll DOWN = zoom OUT
                zoom_scale /= 1.1
            
            # Clamp zoom to reasonable bounds
            zoom_scale = max(0.0001, min(100.0, zoom_scale))
            print(f"[SPAWNER] Zoom adjusted: {zoom_scale:.2f}x")
        
        return zoom_scale
    
    # ───────────────────────────────────────────────────────────────────────────────────
    # LEFT-CLICK HANDLER: MOUSEBUTTONDOWN for left mouse button (button 1)
    # ───────────────────────────────────────────────────────────────────────────────────
    # THE CRITICAL GATING LOGIC:
    # - If is_shifting=True: Treat as slingshot tool activation. Capture world-space
    #   anchor coordinates and set is_slingshotting=True to enable visual feedback.
    # - If is_shifting=False: DO NOT CONSUME the event. Let the caller handle it
    #   (camera panning in main.py). This allows normal left-click dragging for
    #   camera movement when spawner is inactive.
    
    elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
        # Only activate slingshot if Shift is currently held
        if is_shifting:
            # ───────────────────────────────────────────────────────────────────────────
            # SLINGSHOT DRAG START: Convert mouse click to world coordinates
            # ───────────────────────────────────────────────────────────────────────────
            # The user clicked while Shift was held. We're now in "slingshot mode."
            # Capture the click position in WORLD COORDINATES (not screen coordinates).
            
            # Get current mouse position in screen pixels
            mx, my = pygame.mouse.get_pos()
            
            # COORDINATE SYSTEM CONVERSION: Screen → World
            # ─────────────────────────────────────────────────────────────────────────────
            # Why convert? The physics simulation works in world space. The camera system
            # adds pan offsets and applies zoom scaling to convert world→screen for drawing.
            # To reverse this:
            #   world_coord = (screen_coord - pan_offset) / zoom_scale
            #
            # Example: If pan_x=100, zoom=2.0, and user clicks at screen x=200:
            #   world_x = (200 - 100) / 2.0 = 50 (world coordinate)
            # When we spawn the planet at world x=50 and render it:
            #   screen_x = (50 * 2.0) + 100 = 200 (matches click position ✓)
            
            world_x = (mx - pan_x) / zoom_scale
            world_y = (my - pan_y) / zoom_scale
            
            # Lock in the anchor coordinates for this slingshot drag session
            sling_start_x = world_x
            sling_start_y = world_y
            
            # Enable slingshot visuals (trajectory, ghost planet, telemetry)
            is_slingshotting = True
            
            print(f"[SPAWNER] Slingshot STARTED at world ({sling_start_x:.2f}, {sling_start_y:.2f})")
        # else: Shift not held, don't consume event. Let main.py camera logic handle it.
    
    # ───────────────────────────────────────────────────────────────────────────────────
    # LEFT-CLICK RELEASE HANDLER: MOUSEBUTTONUP for left mouse button (button 1)
    # ───────────────────────────────────────────────────────────────────────────────────
    # When the user releases the left mouse button, check if we're actively slingshotting.
    # If yes: Calculate velocities, invoke the planet spawner callback, and disable
    # slingshot mode. If no: Nothing happens (camera panning was handled elsewhere).
    
    elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
        if is_slingshotting:
            # ───────────────────────────────────────────────────────────────────────────
            # SLINGSHOT DRAG END: Calculate velocity and spawn planet
            # ───────────────────────────────────────────────────────────────────────────
            # User released the mouse. We're in slingshot mode, so finalize the spawn.
            
            # Disable slingshot mode first (prevents re-triggering on release)
            is_slingshotting = False
            
            # Get current mouse position in screen pixels
            mx, my = pygame.mouse.get_pos()
            
            # Convert current mouse position to world coordinates (same formula as drag start)
            current_world_x = (mx - pan_x) / zoom_scale
            current_world_y = (my - pan_y) / zoom_scale
            
            # VELOCITY CALCULATION: Drag distance → physics velocity
            # ─────────────────────────────────────────────────────────────────────────────
            # Calculate the displacement vector (in world space) from drag anchor to release:
            dx = current_world_x - sling_start_x
            dy = current_world_y - sling_start_y
            
            # INVERTED SLINGSHOT PHYSICS:
            # The velocity is OPPOSITE to the drag direction. Why?
            # - User drags DOWN-RIGHT → we want planet shot UP-LEFT (inverted direction).
            # - This creates an intuitive "pull back to fire" mechanic (like a slingshot).
            # - The 0.5 scale factor controls response sensitivity (lower = slower).
            
            vx = -dx * 0.5
            vy = -dy * 0.5
            
            # ───────────────────────────────────────────────────────────────────────────
            # PLANET SPAWNING: Invoke callback with calculated parameters
            # ───────────────────────────────────────────────────────────────────────────
            # Call the add_planet_callback function (provided by main.py) with:
            # - Position: (sling_start_x, sling_start_y) = where player clicked
            # - Velocity: (vx, vy) = calculated inverted drag vector
            # - Mass: custom_mass = user-selected via Shift+Scroll
            
            print(f"[SPAWNER] Slingshot RELEASED - spawning planet at ({sling_start_x:.2f}, {sling_start_y:.2f}) "
                  f"with velocity ({vx:.2f}, {vy:.2f}) and mass {custom_mass:.1f}")
            add_planet_callback(sling_start_x, sling_start_y, vx, vy, custom_mass)
        # else: Not in slingshot mode, so this left-click release is from camera panning.
        #       Let main.py handle it (set is_dragging=False).
    
    return zoom_scale


# ============================================================================
# RENDERING
# ============================================================================

def render_spawner_hud(surface, font):
    # Render the current mass setting as a text string
    # Shows "Mass: XXX.X" where XXX.X is the custom_mass value
    mass_text = f"Mass: {custom_mass:.1f}"
    
    # Render text surface (cyan color for consistency with slingshot visuals)
    text_surface = font.render(mass_text, True, (200, 200, 255))
    
    # Position below main HUD (main HUD is at y=10, this is at y=80)
    # Provides clear separation between game telemetry and spawner info
    surface.blit(text_surface, (10, 80))


def render_slingshot_visuals(surface, zoom_scale, pan_x, pan_y, font):
    # ───────────────────────────────────────────────────────────────────────────────────
    # EARLY EXIT: Only render if actively slingshotting
    # ───────────────────────────────────────────────────────────────────────────────────
    # This check prevents any rendering overhead when the tool is inactive.
    # The spawner visuals appear ONLY during the drag action.
    
    if not is_slingshotting:
        return
    
    # ───────────────────────────────────────────────────────────────────────────────────
    # GATHER RENDERING DATA: Convert world anchor + current mouse to screen coordinates
    # ───────────────────────────────────────────────────────────────────────────────────
    
    # Get current mouse position in screen pixel coordinates
    mx, my = pygame.mouse.get_pos()
    
    # Convert slingshot anchor (world-space) to screen pixels for rendering
    # Formula: screen_coord = (world_coord * zoom_scale) + pan_offset
    # This reverses the camera transformation used in main.py when drawing planets.
    start_px = sling_start_x * zoom_scale + pan_x
    start_py = sling_start_y * zoom_scale + pan_y
    
    # Convert current mouse position (screen pixels) to world coordinates
    # Formula: world_coord = (screen_coord - pan_offset) / zoom_scale
    # This allows us to calculate drag distance in world-space for physics.
    current_world_x = (mx - pan_x) / zoom_scale
    current_world_y = (my - pan_y) / zoom_scale
    
    # Calculate drag displacement in world space
    # dx/dy represent the vector from anchor to current cursor position
    dx = current_world_x - sling_start_x
    dy = current_world_y - sling_start_y
    
    # INVERT the displacement to get the resulting velocity
    # (This is the "pull back to fire" mechanic)
    vx = -dx * 0.5
    vy = -dy * 0.5
    
    # Calculate total speed magnitude for telemetry and arrow rendering
    speed = math.sqrt(vx**2 + vy**2)
    
    # ─────────────────────────────────────────────────────────────────────────────────────
    # VISUAL ELEMENT 1: Ghost Planet Circle
    # ─────────────────────────────────────────────────────────────────────────────────────
    # Draw an unfilled circle outline at the drag anchor point, representing the planet
    # that will be spawned. The radius is derived from the custom_mass value.
    
    # Calculate visual radius based on mass
    # Formula: larger mass → larger visual radius
    # sqrt(mass) * 0.5 is a rough scaling that makes heavier planets visually larger
    # max(5, ...) ensures minimum visibility (radius cannot go below 5 pixels in world space)
    radius = max(5, math.sqrt(custom_mass) * 0.5)
    
    # Convert visual radius from world coordinates to screen pixels
    # This scales the planet preview based on zoom level
    radius_px = int(radius * zoom_scale)
    
    # Draw unfilled circle outline (color: light blue, 2px line width)
    # This shows where the planet will appear
    pygame.draw.circle(surface, (150, 150, 255), (int(start_px), int(start_py)), 
                       radius_px, 2)
    
    # ─────────────────────────────────────────────────────────────────────────────────────
    # VISUAL ELEMENT 2: Inverted Slingshot Trajectory Arrow
    # ─────────────────────────────────────────────────────────────────────────────────────
    # Draw an arrow showing the INVERTED drag vector. This represents the velocity
    # that will be imparted to the spawned planet.
    
    # Calculate arrowhead position: mirror the current cursor across the anchor
    # If user drags FROM anchor TO cursor, the arrow points the OPPOSITE way
    # This creates the intuitive "pull back to fire" visual feedback
    arrow_px = start_px - (mx - start_px)
    arrow_py = start_py - (my - start_py)
    
    # Draw main trajectory line from anchor to arrowhead
    pygame.draw.line(surface, (100, 200, 255), (start_px, start_py), 
                     (arrow_px, arrow_py), 2)
    
    # Draw arrowhead (triangle) only if speed is meaningful (>1.0 units/sec)
    # This prevents tiny triangles for nearly-stationary drags
    if speed > 1.0:
        # Calculate arrow direction and magnitude
        arrow_len = math.sqrt((arrow_px - start_px)**2 + (arrow_py - start_py)**2)
        
        if arrow_len > 0:
            # Normalize direction vector (unit length)
            ux = (arrow_px - start_px) / arrow_len
            uy = (arrow_py - start_py) / arrow_len
            
            # Calculate perpendicular vector (rotated 90 degrees)
            # Used to create the triangular arrowhead shape
            perp_x, perp_y = -uy, ux
            
            # Arrowhead tip point (at arrow endpoint)
            p1 = (int(arrow_px), int(arrow_py))
            
            # Left wing of arrowhead (left side of triangle base)
            arrow_size = 10
            p2 = (int(arrow_px - ux * arrow_size - perp_x * arrow_size * 0.5),
                  int(arrow_py - uy * arrow_size - perp_y * arrow_size * 0.5))
            
            # Right wing of arrowhead (right side of triangle base)
            p3 = (int(arrow_px - ux * arrow_size + perp_x * arrow_size * 0.5),
                  int(arrow_py - uy * arrow_size + perp_y * arrow_size * 0.5))
            
            # Fill triangle (color: light blue matching trajectory line)
            pygame.draw.polygon(surface, (100, 200, 255), [p1, p2, p3])
    
    # ─────────────────────────────────────────────────────────────────────────────────────
    # VISUAL ELEMENT 3: Live Telemetry Text Block
    # ─────────────────────────────────────────────────────────────────────────────────────
    # Display a semi-transparent HUD box showing:
    # - Current mass preset
    # - X and Y velocity components (calculated from drag)
    # - Total speed magnitude
    # This gives real-time feedback about what the spawned planet's motion will be.
    
    # Build telemetry data strings
    telemetry_lines = [
        f"Mass: {custom_mass:.1f}",    # User-selected mass (via Shift+Scroll)
        f"vx: {vx:.2f}",               # Inverted X velocity component
        f"vy: {vy:.2f}",               # Inverted Y velocity component
        f"Speed: {speed:.2f}"          # Total velocity magnitude
    ]
    
    # Create telemetry surface (slightly larger than text for padding)
    # Height: 4 lines * 20px per line + 10px padding = 90px
    telemetry_surface = pygame.Surface((120, len(telemetry_lines) * 20 + 10))
    
    # Fill background with dark semi-transparent color (looks good on any background)
    telemetry_surface.fill((30, 30, 40))
    
    # Set transparency (200/255 = ~78% opaque)
    telemetry_surface.set_alpha(200)
    
    # Render each telemetry line onto the surface
    for i, line in enumerate(telemetry_lines):
        # Render text string as surface (light blue color)
        text = font.render(line, True, (150, 200, 255))
        
        # Position text within the telemetry box (5px padding from edges)
        telemetry_surface.blit(text, (5, 5 + i * 20))
    
    # Position the telemetry box on-screen
    # Placement: to the right and slightly above the ghost planet
    # - X: anchor_x + circle_radius + 10px buffer
    # - Y: anchor_y - (line_count * 10)px (above the planet)
    telemetry_x = int(start_px + radius_px + 10)
    telemetry_y = int(start_py - len(telemetry_lines) * 10)
    
    # Blit telemetry box onto main surface
    surface.blit(telemetry_surface, (telemetry_x, telemetry_y))


# ============================================================================
# PLACEHOLDER CALLBACK
# ============================================================================

def placeholder_add_planet(x, y, vx, vy, mass):
    """
    Placeholder function for planet creation.
    Replace with your actual planet spawning logic.
    """
    print(f"[SPAWN] Planet at ({x:.2f}, {y:.2f}) "
          f"with velocity ({vx:.2f}, {vy:.2f}) and mass {mass:.1f}")
