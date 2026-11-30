import cyberpi, mbuild, mbot2, sys

# https://raw.githubusercontent.com/CitywideMars50/Mars-Rover-Group-6/refs/heads/main/main.py

N = 0
E = 1
S = 2
W = 3
directions = [N, E, S, W]
target_yaws = [0, -90, 180, 90]
current_dir = N
finished_exploring = False
drive_slow = False
water_count = 0

colours = ["RED", "YELLOW", "WHITE", "PINK", "BLACK", "BLUE", "GREY", "LIGHT GREEN", "DARK RED", "DARK YELLOW", "DARK GREEN"]
colour_vars = []

x = 0
y = 0

direction_nums = [
    (0, 1),
    (1, 0),
    (0, -1),
    (-1, 0)
    ]
history = []
visited_positions = [(x, y)]
ONE_UNIT = 20

def reset():
    cyberpi.reset_yaw()
    mbot2.drive_speed(0,0)
    cyberpi.mbot2.EM_reset_angle("all")
    
def finished_message():
    cyberpi.console.clear()
    cyberpi.console.println("Returned HOME!")
    cyberpi.console.println("Collected " + str(water_count) + " Water")

def normalise_angle(target_theta, current_yaw):
    return ((target_theta - current_yaw + 180) % 360) - 180

def clip_speed(value, min_v, max_v):
    if value > max_v: return (max_v)
    if value < min_v: return (min_v)
    return value
    
def turn_to(target_dir):
    global current_dir
    
    difference = (target_dir - current_dir) % 4
    
    if target_dir not in directions:
        return
    target_theta = target_yaws[target_dir]
    
    if current_dir != target_dir:
        #difference is how many directions to rotate by to face
        #target direction
        turn_to_angle(target_theta)
    current_dir = target_dir

def turn_to_angle(target_theta):
    speed = 0
    settled_count = 0
    loop_count = 0
    MAX_LOOPS = 10000
    PK_CONST = 0.6
    MAX_TURN_SPEED = 60
    MIN_TURN_SPEED = 2
    ANGLE_THRESHOLD = 0.4
    
    mbot2.drive_speed(0,0)
    cyberpi.mbot2.EM_reset_angle("all")
    
    start_yaw = cyberpi.get_yaw()
    
    while loop_count < MAX_LOOPS:
        current_yaw = cyberpi.get_yaw()
        error = normalise_angle(target_theta, current_yaw)
        if abs(error) <= ANGLE_THRESHOLD:
            settled_count += 1
            if settled_count > 5:
                break
            mbot2.drive_speed(0,0)
        else:
            settled_count = 0
            speed = clip_speed(abs(error) * PK_CONST, MIN_TURN_SPEED, MAX_TURN_SPEED)
            if error < 0:
                mbot2.drive_speed(speed, speed)
            else:
                mbot2.drive_speed(-speed, -speed)
        loop_count += 1
    mbot2.drive_speed(0,0)

def move(target_dir, historyFlag=True):
    global history, visited_positions, finished_exploring
    if target_dir not in directions:
        return
    global x, y
    previous_state = [x, y, current_dir]
    turn_to(target_dir)
    if drive_slow:
        mbot2.straight(ONE_UNIT, speed=10)
    else:
        mbot2.straight(ONE_UNIT)
    #do collision detection here/slower moving here
    dx, dy = direction_nums[target_dir]
    x += dx
    y += dy
    
    if historyFlag:
        history.append(previous_state)
    visited_positions.append((x, y))

def get_rgb(sensor):
    red = mbuild.quad_rgb_sensor.get_red(sensor)
    green = mbuild.quad_rgb_sensor.get_green(sensor)
    blue = mbuild.quad_rgb_sensor.get_blue(sensor)
    return (red, green, blue)

def get_terrain():
    global colour_vars
    
    U_TOL = 40
    L_TOL = 41
    
    l1_rgb = get_rgb("L1")
    l2_rgb = get_rgb("L2")
    r1_rgb = get_rgb("R1")
    r2_rgb = get_rgb("R2")

    r = int((l1_rgb[0] + l2_rgb[0] + r1_rgb[0] + r2_rgb[0]) / 4)
    g = int((l1_rgb[1] + l2_rgb[1] + r1_rgb[1] + r2_rgb[1]) / 4)
    b = int((l1_rgb[2] + l2_rgb[2] + r1_rgb[2] + r2_rgb[2]) / 4)
    
    for colour in colour_vars:
        if r in range(colour[1][0]-L_TOL, colour[1][0]+U_TOL) and g in range(colour[1][1]-L_TOL, colour[1][1]+U_TOL) and b in range(colour[1][2]-L_TOL, colour[1][2]+U_TOL):
                return colour[0]
    return None
    
def robot_update():
    global drive_slow
    cyberpi.led.off(id='all')
    drive_slow = False
    colour = get_terrain()
    if colour != None:
        cyberpi.audio.play_tone(659, 0.15)
    if colour == "BLUE":
        collect_water()
    elif colour == "DARK YELLOW" or colour == "YELLOW":
        drive_slow = True
        cyberpi.console.println("SAND DETECTED")
        cyberpi.led.on(255, 0, 0, id='all')
    elif colour == "WHITE":
        cyberpi.console.println("ICE DETECTED")
        cyberpi.led.on(255, 255, 255, id='all')
    if finished_exploring and (colour == "LIGHT GREEN" or colour == "DARK GREEN"):
        finished_message()
        sys.exit()
        
def collect_water():
    global water_count
    pressed = False
    cyberpi.console.println("Collect water? A:Yes, B:No")
    while not pressed:
        if cyberpi.controller.is_press('a'):
            water_count += 1
            cyberpi.console.println("Water Collected")
            pressed = True
        elif cyberpi.controller.is_press('b'):
            cyberpi.console.println("Water abandoned")
            pressed = True
    return

def scan_colour(label, sensor=1):
    cyberpi.console.clear()
    cyberpi.console.println("Place Over: " + label)
    cyberpi.console.println(" ")
    cyberpi.console.println("Press A")

    while not cyberpi.controller.is_press("a"):
        cyberpi.time.sleep(0.05)
        # Repeats every 0.05 seconds until a is pressed

    r, g, b = get_rgb(sensor)

    # Beep to confirm scan and light CyberPi led with the scanned RGB colour
    cyberpi.audio.play_tone(880, 0.15)
    cyberpi.led.on(r, g, b, id="all")

    cyberpi.console.clear()
    cyberpi.console.println(label + ": " + str((r, g, b)))

    while cyberpi.controller.is_press("a"):
        cyberpi.time.sleep(0.05)
        # Pauses for 0.05 seconds to ensure a doulbe press dosent happen

    cyberpi.time.sleep(0.4)
    return (r, g, b)
    
def start_tone():
    cyberpi.audio.play_tone(659, 0.15)
    cyberpi.audio.play_tone(1047, 0.25)

for item in colours:
    colour_vars.append((item, scan_colour(item)))
    
cyberpi.led.off()
cyberpi.console.clear()
cyberpi.console.println("Calibration Done!")
start_tone()

cyberpi.console.clear()
cyberpi.console.println("PRESS A TO BEGIN")
while not cyberpi.controller.is_press("a"):
    cyberpi.time.sleep(0.05)

cyberpi.console.println("Mars Rover is Booting Up")
cyberpi.led.on(255, 0, 0, id='all') #Turn on all LED's Red
cyberpi.time.sleep(3)
reset()
start_tone()
cyberpi.led.on(0, 255, 0, id='all')

direction_plan = [E, E, S, W, W, N, W, N, N, N, W]

for direction in direction_plan:
    move(direction)
    robot_update()
finished_exploring = True

for item in history:
    if item[2] > 1:
        item[2] = item[2] - 2
    else:
        item[2] = item[2] + 2

history.reverse()
for item in history:
    move(item[2], False)
    robot_update()
