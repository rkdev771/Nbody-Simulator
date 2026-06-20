
# Physics Engine: N-Body Orbital Simulation

An interactive sandbox physics engine that simulates realistic orbital mechanics and gravitational interactions. Built as an AP Computer Science final project, this application demonstrates core competencies in game development, physics simulation, object-oriented design, and real-time rendering.

## Overview

This project implements a fully functional n-body physics simulator with an intuitive UI for creating and manipulating celestial bodies. Users can observe complex orbital dynamics—from simple two-body systems to multi-system galaxies—all in real-time with interactive camera controls and a dynamic planet spawning system.

**Key Features:**
- Real-time gravitational physics simulation using Newton's law of universal gravitation
- Interactive planet spawning with visual trajectory preview (slingshot tool)
- Multiple pre-configured orbital systems (solar systems, binary stars, galaxy simulations)
- Camera controls with pan and zoom capabilities
- Orbital trail visualization for tracking body trajectories
- Live telemetry and body statistics display
- Adjustable time scaling for temporal control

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

The simulation includes several pre-configured systems to demonstrate different orbital scenarios:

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
A supermassive black hole orbited by four complete solar systems, each with its own planets. This is the default loaded system and showcases the engine's capability to handle complex hierarchical orbital structures.

**Structure:**
- Central black hole (mass: 1,000,000)
- 4 orbiting stars with 2-5 planets each
- Total of 17 bodies demonstrating stable galactic dynamics

## Code Architecture & Design

### Object-Oriented Design

**Body Class (`models.py`):**
The core physics entity. Each body encapsulates:
- **State variables**: position (x, y), velocity (vx, vy), mass, radius, color
- **Physics methods**: `apply_gravity()`, `update_position()`
- **Rendering attributes**: trail history, visual radius (auto-scaled by mass)

This design allows bodies to be treated as independent agents with self-contained physics logic, enabling easy addition of new features (collision detection, drag forces, etc.).

### Separation of Concerns

The codebase is divided into three distinct modules:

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
   - Completely isolated spawner workflow (Shift-gated)
   - Coordinate system translation (screen ↔ world)
   - Event filtering to prevent interference with other systems
   - Slingshot UI with trajectory preview

**Benefit:** Each module has a single responsibility, making the code modular, testable, and maintainable.

### Shift-Gated Spawner Architecture

The planet spawner demonstrates sophisticated event handling through a gated architecture:

- **State tracking**: `is_shifting` boolean continuously updated on Shift key press/release
- **Event filtering**: Spawner only intercepts left-clicks when `is_shifting=True`
- **Non-interference**: When Shift is not held, all events pass through to main.py for normal camera controls
- **Coordination**: Spawner and main.py communicate through a single callback function, avoiding tight coupling

This design allows the spawner to be a powerful, self-contained tool without complicating the main event loop.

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

The gravitational calculation has **O(n²) time complexity**—each body must calculate forces from all other bodies. This is a fundamental limitation of n-body physics.

### Performance Benchmarks

- **~20 bodies**: 60 FPS (smooth)
- **~50 bodies**: 40-50 FPS (playable)
- **~100 bodies**: 15-25 FPS (noticeable slowdown)
- **Stress test (100+ bodies)**: Significant frame rate degradation

The `stress_test_system` is included for demonstration, but performance on typical machines drops substantially above ~50 bodies. For better performance with many bodies, consider:
- Spatial partitioning (quadtree/octree) for approximate distant forces
- GPU acceleration for force calculations
- Physics multi-threading

### Optimization Techniques Used

1. **Minimum distance check**: Prevents division-by-zero and extreme forces at very close distances
2. **Timestep clamping**: Prevents instability from large framerate fluctuations
3. **Trail length limiting**: Restricts orbital trail rendering to 400 points per body

## Technical Skills Demonstrated

This project showcases competencies in:

- **Object-Oriented Programming**: Class design, encapsulation, method organization
- **Physics Simulation**: Numerical integration, vector math, orbital mechanics
- **Game Development**: Real-time rendering loop, input handling, camera systems
- **Event-Driven Architecture**: Pygame event handling, state machines, event filtering
- **Coordinate Systems**: 2D transformations, pan/zoom camera implementation
- **UI/UX Design**: Interactive feedback (slingshot preview, telemetry display, hover tooltips)
- **Code Organization**: Modular design, separation of concerns, single responsibility principle
- **Problem Solving**: Handling complex edge cases (coordinate conversion, event gating, rendering optimization)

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

completely open source this project was created as an educational final project for AP Computer Science.

---

*For questions or more information about this project, please reach out.*
