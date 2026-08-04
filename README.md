# N-Body Orbital Simulation

A small 2D sandbox built with Pygame that simulates gravity between a handful of bodies using Newton's law of universal gravitation. This was my final project for AP Computer Science — it's not a general-purpose physics engine, just a self-contained simulation with a planet-spawning tool built on top of it.

## Overview

Bodies attract each other according to basic Newtonian gravity, updated every frame with simple Euler integration. You can pan/zoom the camera, spawn planets with a click-and-drag "slingshot" tool, and load a few pre-configured starting layouts (defined in code, not selectable from the UI).

**What it does:**
- Real-time gravity simulation between all bodies (Newton's law of universal gravitation)
- Click-and-drag planet spawning with a live trajectory preview (slingshot tool)
- A few pre-configured starting layouts in the code (solar system, binary stars, a galaxy-scale layout, etc.)
- Camera pan and zoom
- Orbital trail rendering per body
- A hover tooltip and per-body stats display
- Adjustable simulation speed (time scale)

## Quick Start

### Installation

Requires Python 3.8+ and pygame:
```bash
pip install pygame
```

### Running the Simulation

```bash
python main.py
```

The application launches with a pre-loaded galactic system. Use the interactive controls below to explore.

## Controls

### Keyboard Input

| Key | Action |
|-----|--------|
| **Shift + Left Click** | Activate slingshot tool to spawn planets with custom velocity |
| **Shift + Scroll** | Adjust spawn mass (±10 per tick) |
| **Shift + Left/Right Arrow** | Multiply/divide mass by 10 |
| **Left Click + Drag** | Pan camera (when Shift is not held) |
| **Scroll Wheel** | Zoom camera in/out (1.1x per tick) |
| **I** | Toggle hover tooltip display |
| **P** | Add random planet at cursor position |
| **Backspace** | Remove last planet added |
| **Delete** | Clear all planets |
| **Up Arrow** | Increase time scale by 0.5x |
| **Down Arrow** | Decrease time scale by 0.5x |
| **Right Click** | Remove planet under cursor |

### Mouse Input

**Slingshot Tool (Shift-gated):**
1. Hold **Shift** to enter spawner mode
2. **Click and drag** to define a slingshot trajectory (pull back to fire mechanic)
3. **Release** to spawn the planet with calculated velocity
4. Real-time telemetry shows mass, velocity components, and speed

**Camera Control:**
- **Left click and drag** (without Shift) to pan the view
- **Scroll** (without Shift) to zoom in/out

## Physics Model

### Gravitational Acceleration

The simulation uses **Newton's law of universal gravitation** to calculate forces between bodies:

$$F = G \cdot \frac{m_1 \cdot m_2}{r^2}$$

Where:
- **F** = gravitational force
- **G** = gravitational constant (10.0 in this simulation, arbitrary for game purposes)
- **m₁, m₂** = masses of the two bodies
- **r** = distance between bodies

### Velocity Update

Acceleration is derived from force via Newton's second law, then integrated into velocity:

$$a = \frac{G \cdot m_{other}}{r^2}$$

$$v_{new} = v_{old} + a \cdot \Delta t$$

The acceleration vector is normalized to point from the current body toward the attracting body, ensuring realistic orbital mechanics.

### Position Update

Position updates use simple Euler integration with clamped timesteps:

$$x_{new} = x_{old} + v \cdot \Delta t$$

**Timestep Clamping:** Raw delta time is clamped to [1ms, 100ms] and scaled by `time_scale` to prevent instability and allow temporal control.

### Orbital Velocity Calculation

For circular orbits at distance *r* from a central mass *M*, the required velocity is:

$$v = \sqrt{\frac{G \cdot M}{r}}$$

This formula is used to calculate correct velocities for the pre-built orbital systems.

## Pre-Built Orbital Systems

The simulation includes several pre-configured systems in `main.py`. There's no in-app menu to switch between them — the one that loads on launch is whichever list is assigned to `bodies_list` at the bottom of `main.py` (currently `galaxy_simulation`). To try a different one, edit that line and re-run.

`main.py` also defines `three_body_system` and `galaxy_system` (a smaller version of the galaxy layout), which aren't documented below but work the same way — swap them into `bodies_list` if you want to try them.

### Simple System
A basic sun-planet system with two planets at different orbital distances. Useful for understanding fundamental orbital mechanics.

**Configuration:**
- Central star (mass: 100,000) at rest
- Inner planet: 100px away, velocity 100 units/s
- Outer planet: 250px away, velocity 63.2 units/s (retrograde)

### Solar System
A realistic-scale model with a sun and four planets at varying distances, demonstrating how orbital velocity decreases with distance.

**Highlights:**
- Planet 1 (rocky): Fast, close orbit (100px, v=100)
- Planet 2 (habitable): Moderate orbit (250px, v=63.24)
- Planet 3 (gas giant): Slower, farther orbit (400px, v=50)
- Planet 4 (ice giant): Outermost, slowest orbit (600px, v=40.82)

### Binary Star System
Two equal-mass stars orbiting a common barycenter with a circumbinary planet. Demonstrates how complex gravitational interactions produce stable, multi-body orbits.

**Configuration:**
- Star A & B: 100px apart, counter-rotating at ±35.35 units/s
- Circumbinary planet: Orbits both stars at 500px distance

### Galaxy Simulation
A supermassive black hole orbited by four solar systems, each with its own planets orbiting a local star, which itself orbits the black hole. This is the default system loaded on launch.

**Structure:**
- Central black hole (mass: 1,000,000)
- 4 orbiting stars with 2-5 planets each
- 19 bodies total

## Code Structure

### Body Class (`models.py`)

Each body holds:
- **State**: position (x, y), velocity (vx, vy), mass, radius, color
- **Physics methods**: `apply_gravity()`, `update_position()`
- **Rendering**: trail history, visual radius (scaled from mass)

### Module split

The code is split across three files:

1. **main.py** - Application orchestration
   - Event loop and input handling (except spawner-specific logic)
   - Physics update loop and timestep management
   - Rendering pipeline (camera transforms, HUD, body visualization)
   - Camera control (pan/zoom)

2. **models.py** - Physics simulation core
   - Body physics state and dynamics
   - Gravitational calculations (no rendering or I/O)
   - Completely decoupled from pygame for potential reuse

3. **planet_spawner.py** - Interactive planet creation system
   - Spawner workflow gated behind the Shift key
   - Coordinate system translation (screen ↔ world)
   - Event filtering so it doesn't interfere with camera controls
   - Slingshot UI with trajectory preview

### Shift-Gated Spawner

The spawner only activates while Shift is held, so it doesn't compete with normal camera panning:

- `is_shifting` is a boolean toggled on Shift press/release
- Left-clicks are only intercepted by the spawner when `is_shifting=True`
- When Shift isn't held, clicks/drags pass through to `main.py`'s camera controls
- The spawner and `main.py` communicate through a single callback function

### Coordinate System Management

A critical challenge in interactive graphics is coordinating between different coordinate systems:

- **World coordinates**: Physics simulation space (bodies at arbitrary positions)
- **Screen coordinates**: Pixel positions on the display
- **Camera system**: Pan offset + zoom scale transforms world → screen

The codebase explicitly manages these conversions:
```
screen = (world * zoom_scale) + pan_offset
world = (screen - pan_offset) / zoom_scale
```

Every user interaction (click, drag) is converted from screen to world coordinates before being used in physics calculations. Conversely, all rendering transforms world to screen before drawing.

### Inverted Slingshot Physics

The slingshot spawner implements an intuitive "pull back to fire" mechanic through inverted vector math:

```
velocity = -drag_displacement * 0.5
```

This creates visual feedback where dragging DOWN-RIGHT results in the planet shooting UP-LEFT—matching real-world slingshot behavior. The 0.5 scale factor is a tunable parameter for controlling spawn velocity sensitivity.

## Performance Considerations

### N-Body Complexity

The gravity calculation is **O(n²)** — every body calculates forces against every other body each frame. This is the main scaling limit; it'll get slow as body count grows, though I haven't formally benchmarked at what count that happens on a given machine (there's a `stress_test_system` in `main.py` you can load to see for yourself — despite the comment in the code, it currently generates ~100 bodies, not 1000).

Ways this could be made faster, if I revisit it:
- Spatial partitioning (quadtree/octree) for approximate distant forces
- GPU acceleration for force calculations
- Multi-threading the physics update

### A couple of small mitigations already in place

1. **Minimum distance check**: avoids division-by-zero and force spikes at very close range
2. **Timestep clamping**: keeps physics stable if the framerate stutters
3. **Trail length limit**: caps each body's rendered trail at 400 points

## Future Enhancement Ideas

- Collision detection and merging of bodies
- Preset orbital system selector
- System for users to create custom systems
- Performance metrics display (calculation time, body count)
- QOL improvements: more intuitive controls, greater user control, etc.
  

## File Structure

```
.
├── main.py              # Application entry point, event loop, rendering
├── models.py            # Body class and physics calculations
├── planet_spawner.py    # Interactive spawner system with slingshot tool
└── README.md            # This file
```

## Requirements

- Python 3.8+
- pygame 2.0+

## License

MIT LICENSE

---

*Built for AP Computer Science.*
