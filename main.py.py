# -*- coding: utf-8 -*-
import pygame
import math
import random
import time
import asyncio

# 1. Config
pygame.init()
WIDTH, HEIGHT = 441, 750
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Brick Breaker Web")
clock = pygame.time.Clock()

font_main = pygame.font.SysFont("arial", 22)
font_plus = pygame.font.SysFont("arial", 24, bold=True)
WHITE, BLACK, RED, BLUE, GREEN = (255, 255, 255), (30, 30, 30), (255, 50, 50), (70, 130, 180), (50, 220, 50)
YELLOW, ORANGE, GRAY = (255, 215, 0), (255, 140, 0), (180, 180, 180)
RAINBOW_COLORS = [RED, ORANGE, YELLOW, GREEN, (0, 255, 255), BLUE, (160, 32, 240)]

start_pos = [WIDTH // 2, HEIGHT - 50]
ball_radius = 8
base_speed = 10
RECALL_SPEED = 40 

balls, bricks, items, trails = [], [], [], []
max_ball_count, level = 1, 1
current_turn_attr = "normal"
items_eaten = {"electric": False, "fire": False}
is_firing, turn_active = False, False

BRICK_COUNT_X, BRICK_W, BRICK_H = 7, 63, 40

def is_cell_empty(x, y):
    for b in bricks:
        if b["rect"].collidepoint(x + 5, y + 5): return False
    for i in items:
        if abs(i["pos"][0] - (x + BRICK_W//2)) < 5 and abs(i["pos"][1] - (y + BRICK_H//2)) < 5: return False
    return True

def spawn_row(current_level, rows=1, min_bricks=0):
    new_brick_count = 0
    empty_slots = []
    for r in range(rows):
        target_y = 100 - (r * BRICK_H)
        for col in range(BRICK_COUNT_X):
            target_x = col * BRICK_W
            if not is_cell_empty(target_x, target_y): continue
            rand = random.random()
            if rand < 0.40:
                bricks.append({"rect": pygame.Rect(target_x, target_y, BRICK_W, BRICK_H), "hp": current_level})
                new_brick_count += 1
            elif rand < 0.55:
                i_type = random.choices(["plus", "electric", "fire"], weights=[0.7, 0.15, 0.15])[0]
                items.append({"pos": [target_x + BRICK_W//2, target_y + BRICK_H//2], "type": i_type})
            else:
                empty_slots.append((target_x, target_y))
    while new_brick_count < min_bricks and empty_slots:
        pos = random.choice(empty_slots)
        bricks.append({"rect": pygame.Rect(pos[0], pos[1], BRICK_W, BRICK_H), "hp": current_level})
        empty_slots.remove(pos)
        new_brick_count += 1

def draw_prediction(start, direction):
    curr_pos, curr_dir = list(start), list(direction)
    points = [tuple(curr_pos)]
    for _ in range(5):
        tx = (WIDTH - ball_radius - curr_pos[0]) / curr_dir[0] if curr_dir[0] > 0 else (ball_radius - curr_pos[0]) / curr_dir[0] if curr_dir[0] < 0 else float('inf')
        ty = (ball_radius - curr_pos[1]) / curr_dir[1] if curr_dir[1] < 0 else float('inf')
        t = min(tx, ty)
        if t == float('inf') or t > 1500: break
        curr_pos[0] += curr_dir[0] * t
        curr_pos[1] += curr_dir[1] * t
        points.append(tuple(curr_pos))
        if tx < ty: curr_dir[0] *= -1
        else: curr_dir[1] *= -1; break
    for i in range(len(points) - 1):
        p1, p2 = points[i], points[i+1]
        dist = math.sqrt((p2[0]-p1[0])**2 + (p2[1]-p1[1])**2)
        for s in range(0, int(dist), 15):
            frac = s / dist
            pygame.draw.circle(screen, GRAY, (int(p1[0] + (p2[0]-p1[0])*frac), int(p1[1] + (p2[1]-p1[1])*frac)), 2)

spawn_row(level, rows=3, min_bricks=8)

async def main():
    global is_firing, turn_active, fired_count, level, current_turn_attr, items_eaten, max_ball_count, items, start_pos
    
    running = True
    fired_count, fire_timer, fire_interval = 0, 0, 5

    while running:
        current_time_ms = pygame.time.get_ticks()
        screen.fill(WHITE)
        mouse_pos = pygame.mouse.get_pos()
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.MOUSEBUTTONUP and not turn_active:
                dx, dy = mouse_pos[0] - start_pos[0], mouse_pos[1] - start_pos[1]
                dist = math.sqrt(dx**2 + dy**2)
                if dist > 0 and dy < -30:
                    is_firing, turn_active = True, True
                    fire_dir = [dx/dist, dy/dist]
                    fired_count, fire_timer = 0, 0

        if is_firing:
            fire_timer += 1
            if fire_timer >= fire_interval:
                speed = base_speed * 1.6 if current_turn_attr in ["electric", "rainbow"] else base_speed
                balls.append({
                    'pos': list(start_pos), 
                    'vel': [fire_dir[0]*speed, fire_dir[1]*speed], 
                    'type': current_turn_attr, 
                    'color_timer': random.randint(0,100),
                    'spawn_time': current_time_ms,
                    'speed_up': False
                })
                fired_count += 1
                fire_timer = 0
                if fired_count >= max_ball_count: is_firing = False

        for ball in balls[:]:
            if not ball['speed_up'] and current_time_ms - ball['spawn_time'] > 3000:
                ball['vel'][0] *= 2
                ball['vel'][1] *= 2
                ball['speed_up'] = True

            if not bricks:
                cv = math.sqrt(ball['vel'][0]**2 + ball['vel'][1]**2)
                if cv > 0: ball['vel'] = [(ball['vel'][0]/cv)*RECALL_SPEED, (ball['vel'][1]/cv)*RECALL_SPEED]

            ball['pos'][0] += ball['vel'][0]
            ball['pos'][1] += ball['vel'][1]
            ball['color_timer'] = ball.get('color_timer', 0) + 1

            if ball['type'] == 'electric': trails.append({'pos': list(ball['pos']), 'color': YELLOW, 'alpha': 150, 'radius': 5})
            elif ball['type'] == 'fire': trails.append({'pos': list(ball['pos']), 'color': ORANGE, 'alpha': 150, 'radius': 7})
            elif ball['type'] == 'rainbow':
                c_idx = (ball['color_timer'] // 3) % len(RAINBOW_COLORS)
                trails.append({'pos': list(ball['pos']), 'color': RAINBOW_COLORS[c_idx], 'alpha': 180, 'radius': 6})

            if ball['pos'][0] <= ball_radius or ball['pos'][0] >= WIDTH - ball_radius: ball['vel'][0] *= -1
            if ball['pos'][1] <= ball_radius: ball['vel'][1] *= -1
            
            ball_r = pygame.Rect(ball['pos'][0]-ball_radius, ball['pos'][1]-ball_radius, ball_radius*2, ball_radius*2)
            
            for brick in bricks[:]:
                if brick["rect"].colliderect(ball_r):
                    ox, oy = min(ball_r.right, brick["rect"].right)-max(ball_r.left, brick["rect"].left), min(ball_r.bottom, brick["rect"].bottom)-max(ball_r.top, brick["rect"].top)
                    if ox < oy: ball['vel'][0] *= -1
                    else: ball['vel'][1] *= -1
                    brick["hp"] -= (3 if ball['type'] in ["fire", "rainbow"] else 1)
                    if brick["hp"] <= 0: bricks.remove(brick)
                    break

            for item in items[:]:
                it_dist = math.sqrt((item["pos"][0]-ball['pos'][0])**2 + (item["pos"][1]-ball['pos'][1])**2)
                if it_dist < ball_radius * 2:
                    if item['type'] == 'plus':
                        max_ball_count += 1
                    else:
                        items_eaten[item['type']] = True
                        current_turn_attr = "rainbow" if (items_eaten["electric"] and items_eaten["fire"]) else item['type']
                        for b in balls:
                            b['type'] = current_turn_attr
                            if current_turn_attr in ["electric", "rainbow"]:
                                cv = math.sqrt(b['vel'][0]**2 + b['vel'][1]**2)
                                if cv > 0:
                                    spd = base_speed * 1.6
                                    if b['speed_up']: spd *= 2
                                    b['vel'] = [(b['vel'][0]/cv)*spd, (b['vel'][1]/cv)*spd]
                    items.remove(item)
                    break

            if ball['pos'][1] >= HEIGHT: balls.remove(ball)

        if not is_firing and not balls and turn_active:
            turn_active = False
            level += 1
            current_turn_attr = "normal"
            items_eaten = {"electric": False, "fire": False}
            for b in bricks: b["rect"].y += BRICK_H
            for i in items: i["pos"][1] += BRICK_H
            if len(bricks) < 5: spawn_row(level, rows=3, min_bricks=8)
            else: spawn_row(level, rows=1)
            items = [i for i in items if i["pos"][1] < HEIGHT - 80]
            if any(b["rect"].y > HEIGHT - 100 for b in bricks): running = False

        for trail in trails[:]:
            trail['alpha'] -= 15
            if trail['alpha'] <= 0: trails.remove(trail)
            else:
                s = pygame.Surface((20, 20), pygame.SRCALPHA)
                pygame.draw.circle(s, (*trail['color'], trail['alpha']), (10, 10), trail['radius'])
                screen.blit(s, (trail['pos'][0]-10, trail['pos'][1]-10))

        for brick in bricks:
            pygame.draw.rect(screen, BLUE, brick["rect"])
            pygame.draw.rect(screen, (50, 100, 150), brick["rect"], 1)
            txt = font_main.render(str(brick["hp"]), True, WHITE)
            screen.blit(txt, (brick["rect"].centerx - txt.get_width()//2, brick["rect"].centery - txt.get_height()//2))

        for item in items:
            i_color = GREEN if item['type'] == 'plus' else (YELLOW if item['type'] == 'electric' else RED)
            pygame.draw.circle(screen, i_color, (int(item["pos"][0]), int(item["pos"][1])), ball_radius)
            if item['type'] == 'plus':
                txt_p = font_plus.render("+", True, WHITE)
                screen.blit(txt_p, (item["pos"][0]-txt_p.get_width()//2, item["pos"][1]-txt_p.get_height()//2 - 2))

        for ball in balls:
            c = RAINBOW_COLORS[(ball['color_timer'] // 5) % len(RAINBOW_COLORS)] if ball['type'] == 'rainbow' else (YELLOW if ball['type'] == 'electric' else (RED if ball['type'] == 'fire' else BLACK))
            pygame.draw.circle(screen, c, (int(ball['pos'][0]), int(ball['pos'][1])), ball_radius)

        if not turn_active:
            dx, dy = mouse_pos[0]-start_pos[0], mouse_pos[1]-start_pos[1]
            dist = math.sqrt(dx**2+dy**2)
            if dist > 0 and dy < -30: draw_prediction(start_pos, [dx/dist, dy/dist])
            p_c = RAINBOW_COLORS[int(time.time()*5)%len(RAINBOW_COLORS)] if current_turn_attr == "rainbow" else (YELLOW if current_turn_attr == "electric" else (RED if current_turn_attr == "fire" else BLACK))
            pygame.draw.circle(screen, p_c, (int(start_pos[0]), int(start_pos[1])), ball_radius)
            info = font_main.render(f"LV: {level}  Balls: {max_ball_count}", True, BLACK)
            screen.blit(info, (10, HEIGHT - 35))

        pygame.display.flip()
        await asyncio.sleep(0)
        clock.tick(60)

    pygame.quit()

asyncio.run(main())