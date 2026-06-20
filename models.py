import math


class Body:
    def __init__(self, x, y, vx, vy, name, mass, color, radius=None):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.name = name
        self.mass = mass
        self.radius = radius
        if self.radius is None:
            self.radius = max(3, min(50, int(mass / 50)))  # Scale radius based on mass, with limits
        self.color = color
        self.trail = []
    

    def __str__(self):        
        return f"Body {self.name}: Mass={self.mass}, Radius={self.radius}, Velocity=({self.vx}, {self.vy})"
    

    def update_position(self, delta_time): #apply velocity to position
        self.x += self.vx * delta_time
        self.y += self.vy * delta_time

    def apply_gravity(self, other, delta_time): #apply gravity(acceleration) to velocity
        dx = other.x - self.x
        dy = other.y - self.y

        distance = math.sqrt(dx**2 + dy**2)
        if distance < 5:
            return  # Avoid division by zero
        
        G = 10 # Gravitational constant (arbitrary value for simulation)
        
        acceleration = G * other.mass / (distance**2) #finds acceleration using the universal law of gravitation
        ax = (dx / distance) * acceleration #normalize the vector
        ay = (dy / distance) * acceleration
        self.vx += ax * delta_time
        self.vy += ay * delta_time