import math
import numpy as np
from reynolds_flocking.reynolds_rules import vector_length
import matplotlib
import matplotlib.pyplot as plt

class Navigation:
    def __init__(self, occupancy_grid_message, goal_x, goal_y):
        info = occupancy_grid_message.info
        self.resolution = info.resolution          # size of one cell in metres
        self.width = info.width                    # number of cells in x
        self.height = info.height                  # number of cells in y
        self.origin_x = info.origin.position.x     # world x of the bottom-left corner
        self.origin_y = info.origin.position.y     # world y of the bottom-left corner
        self.cells = occupancy_grid_message.data   # one long list, row after row

        self.goal_x = goal_x
        self.goal_y = goal_y

        #convert the map list into a numpy array
        grid_2d = np.array(self.cells).reshape((self.height, self.width))
        self.walls = grid_2d >= 50 #if its a wall

        #creats a grid full of inf values with the map size
        self.dist_grid = np.full((self.height, self.width), np.inf)
        self.compute_wavefront()
        self.save_field_image('attraction_field.png')


    def world_to_grid(self, x, y):
        col = int(math.floor((x - self.origin_x) / self.resolution))
        row = int(math.floor((y - self.origin_y) / self.resolution))
        return row, col

    def grid_to_world(self, row, col):
        x = self.origin_x + (col + 0.5) * self.resolution
        y = self.origin_y + (row + 0.5) * self.resolution
        return float(x), float(y)

    def compute_wavefront(self):
        '''BFS/Wavefront from the goal to all the other cells of the map'''
        # convert the world to cells
        goal_row, goal_col = self.world_to_grid(self.goal_x, self.goal_y)

        # Verify if the goal is inside the map grid
        if not (0 <= goal_row < self.height and 0 <= goal_col < self.width):
            return

        #if the goal is in a wall it finish
        if self.walls[goal_row, goal_col]:
            return

        # Create a a map initialized to all False to mark
        # cells that are within a 2-cell radius of any wall.
        near_wall = np.zeros((self.height, self.width), dtype=bool)
        # 5x5 neighborhood around each cell
        # row offsets (dr) from -2 to +2, and column offsets (dc) from -2 to +2.
        for drow in range(-2, 3):
            for dcol in range(-2, 3):
                # Skip (0, 0) because that is the wall cell itself, not a neighbor
                if drow == 0 and dcol == 0:
                    continue

                # Shift the entire 'self.walls' 2D matrix by drow and dcol
                shifted = np.roll(np.roll(self.walls, drow, axis=0), dcol, axis=1)

                # Combine the shifted wall map into 'near_wall' using an OR.
                # If a cell was True in any of the shifted directions, it becomes True
                # in 'near_wall', meaning it is 1 or 2 cells away from an obstacle.
                near_wall = near_wall | shifted
        
        self.dist_grid[goal_row, goal_col] = 0.0

        queue = [(goal_row, goal_col)]
        #definition of x, y, and the distance from the center of the evaluating cell to the
        #center of all surrounding cells
        neighbors = [(-1, 0, 1.0), (1, 0, 1.0), 
                     (0, -1, 1.0), (0, 1, 1.0),
                     (-1, -1, 1.414), (-1, 1, 1.414), (1, -1, 1.414), (1, 1, 1.414)]
  
        # Check all the cells around 
        for row, col in queue:
            current_dist = self.dist_grid[row, col]

            for drow, dcol, step_cost in neighbors:                
                nrow = row + drow
                ncol = col + dcol
                if 0 <= nrow < self.height and 0 <= ncol < self.width:
                    if not self.walls[nrow, ncol]:
                        if near_wall[nrow,ncol]:
                            penalty = 1.4
                        else:
                            penalty = 1.0
                        new_dist = current_dist + step_cost * self.resolution * penalty
                        #if the new distance found is smaller than the distance
                        #already set it changes

                        if new_dist < self.dist_grid[nrow, ncol]:
                            self.dist_grid[nrow, ncol] = new_dist
                            queue.append((nrow, ncol))
                            

    def save_field_image(self, filename='attraction_field.png'):
        """Guarda una imagen del Wavefront (mapa de calor + flechas de dirección)."""
        
        matplotlib.use('Agg')  # Para guardar sin bloquear el nodo de ROS
        

        fig, ax = plt.subplots(figsize=(8, 8))

        # 1. Preparar la matriz para graficar (ocultar paredes/infinitos con NaN)
        plot_grid = np.where(np.isinf(self.dist_grid), np.nan, self.dist_grid)

        extent = [
            self.origin_x,
            self.origin_x + self.width * self.resolution,
            self.origin_y,
            self.origin_y + self.height * self.resolution
        ]

        # 2. Pintar las paredes en negro y el campo de distancias en colores (viridis)
        ax.imshow(self.walls, cmap='Greys', origin='lower', extent=extent, vmin=0, vmax=1)
        im = ax.imshow(plot_grid, cmap='viridis_r', origin='lower', extent=extent, alpha=0.85)
        plt.colorbar(im, ax=ax, label='Distancia al Goal por el laberinto [m]')

        # 3. Calcular y dibujar las flechas del campo de atracción (gradiente)
        # (-gy, -gx) apunta hacia donde disminuye la distancia (hacia el Goal)
        gy, gx = np.gradient(plot_grid)
        step = max(1, self.width // 25)  # Dibujar ~25x25 flechas para que se vea limpio

        rows = np.arange(0, self.height, step)
        cols = np.arange(0, self.width, step)
        C, R = np.meshgrid(cols, rows)

        X = self.origin_x + (C + 0.5) * self.resolution
        Y = self.origin_y + (R + 0.5) * self.resolution
        U = -gx[R, C]
        V = -gy[R, C]

        # Normalizar el tamaño de las flechas para que todas se vean claras
        norm = np.hypot(U, V)
        valid = (norm > 0) & (~np.isnan(norm))
        U[valid] /= norm[valid]
        V[valid] /= norm[valid]

        ax.quiver(X[valid], Y[valid], U[valid], V[valid], color='white', scale=30, width=0.003)

        # 4. Marcar el Goal
        ax.plot(self.goal_x, self.goal_y, 'r*', markersize=16, label=f'Goal ({self.goal_x}, {self.goal_y})')
        ax.set_title('Attraction Field (Wavefront Distance & Force Vectors)')
        ax.set_xlabel('x [m]')
        ax.set_ylabel('y [m]')
        ax.legend(loc='upper right')

        fig.tight_layout()
        fig.savefig(filename, dpi=200)
        plt.close(fig)


    def is_wall(self, x, y):
        """Devuelve True si la coordenada (x, y) en metros cae dentro de una celda que es pared."""
        r, c = self.world_to_grid(x, y)
        if 0 <= r < self.height and 0 <= c < self.width:
            return bool(self.walls[r, c])
        return True  # Fuera del mapa se considera pared

    def has_line_of_sight(self, robot_x, robot_y, neighbor_x, neighbor_y):
            '''
            Checks if the robots neighbor can be seen, since we are wocking with walls in 
            between its necessary to take them into consideracion it return True if there is
            not a wall between robots'''
    
            dx = neighbor_x - robot_x
            dy = neighbor_y - robot_y
    
            distance = vector_length(dx, dy)
    
            if distance < 0.001:
                return True
    
            # Check every half cell on the line of sight from each one
    
            step_size = self.resolution * 0.5
            steps = int(math.ceil(distance / step_size))
    
            for i in range(1, steps):
                t = i / steps
                check_x = robot_x + t * dx
                check_y = robot_y + t * dy
                if self.is_wall(check_x, check_y):
                    return False
    
            return True
    
    def goal_attraction(self, robot, slowdown_radius, weight_goal, max_speed):
        #get the position of the robor
        x_robot = float(robot.x)
        y_robot = float(robot.y)
        #the position of the goal
        goal_x = self.goal_x
        goal_y = self.goal_y
        #get the differens in X and Y
        dist_x = goal_x - x_robot
        dist_y = goal_y - y_robot
        # get the distance
        direct_distance = vector_length(dist_x, dist_y)
        row, col = self.world_to_grid(x_robot, y_robot)

        row = max(0, min(self.height - 1, row))
        col = max(0, min(self.width - 1, col))

        #since we have a radius where if the distance of the robot from the goal is lower than it
        #the robot will start to slow down, but since we have a wavefront method, we are compering 2
        #distances. For example here if direct_distance is 0.5 and teh slowdown_radius is 1.5, the 
        # robot will star slowing down. 
        #the second condition verify if the map cell distance to the goal is lower than the radius.
        #with this the robot will se that probably there is a wall between him and the goal.
        # following with the last example imagine that dist_grid is 8m and slowdown_radius is 1.5m
        # here is where it comes to play this condition.
        if direct_distance < slowdown_radius and self.dist_grid[row, col] < slowdown_radius and self.has_line_of_sight(x_robot, y_robot, self.goal_x, self.goal_y):
            target_dx = dist_x
            target_dy = dist_y
            distance = direct_distance

        else:
            # Create a window of 5X5 on the robot
            row_min = max(0, row - 1)
            row_max = min(self.height, row + 2)
            col_min = max(0, col - 1)
            col_max = min(self.width, col + 2)

            window = self.dist_grid[row_min:row_max, col_min:col_max]

            # get the index of the lowes values from the window
            min_distance = np.argmin(window)
            # get the index of the row and col from the previews index
            best_row_local, best_col_local = np.unravel_index(min_distance, window.shape)

            # since the preview index are local on the window of 5X5 now we get the 
            # global index from the map
            best_row = int(row_min + best_row_local)
            best_col = int(col_min + best_col_local)

            cell_x, cell_y = self.grid_to_world(best_row, best_col)

            curr_x, curr_y = self.grid_to_world(row, col)

            target_dx = cell_x - curr_x
            target_dy = cell_y - curr_y

            
            grid_dist = float(self.dist_grid[row, col])
            if math.isinf(grid_dist):
                distance = direct_distance
            else:
                distance = grid_dist

            #target_dx = cell_x - x_robot
            #target_dy = cell_y - y_robot
            #distance = self.dist_grid[row, col]


        target_norm = vector_length(target_dx, target_dy)

        if direct_distance <= 0.03 or target_norm <= 0.001:
            dir_vx = 0.0
            dir_vy = 0.0
        else:
            #if the distance of from the goal of the robot is lower than a define radius
            #the speed of the robot is multiply by a ration of the distans and the radius
            if distance < slowdown_radius:
                desired_speed = (distance / slowdown_radius)
            #if the distance to the goal is higher then the slow dow radius the max speed is send
            else:
                desired_speed = 1

            dir_vx = (target_dx / target_norm) * desired_speed
            dir_vy = (target_dy / target_norm) * desired_speed
        current_dir_vx = robot.command_vx / max_speed
        current_dir_vy = robot.command_vy / max_speed

        accelx = weight_goal * (dir_vx - current_dir_vx)
        accely = weight_goal * (dir_vy - current_dir_vy)

        return float(accelx), float(accely)



