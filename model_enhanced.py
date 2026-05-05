import numpy as np
import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend for Flask
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import Rectangle, FancyBboxPatch, Wedge, Arc, Circle, Polygon
import random
from matplotlib.lines import Line2D
from matplotlib.path import Path
import matplotlib.patches as mpatches

# Room types with typical size ranges and colors for architectural plans
ROOM_TYPES = [
    {'name': 'Living Room', 'min_area': 15, 'ideal_ratio': 1.3, 'color': '#FFF8DC', 'furniture': True},
    {'name': 'Master Bedroom', 'min_area': 12, 'ideal_ratio': 1.2, 'color': '#E6F3FF', 'furniture': True},
    {'name': 'Bedroom', 'min_area': 10, 'ideal_ratio': 1.2, 'color': '#E6F3FF', 'furniture': True},
    {'name': 'Kitchen', 'min_area': 8, 'ideal_ratio': 1.5, 'color': '#FFE6E6', 'furniture': True},
    {'name': 'Bathroom', 'min_area': 4, 'ideal_ratio': 1.0, 'color': '#E6FFE6', 'furniture': True},
    {'name': 'Dining Room', 'min_area': 10, 'ideal_ratio': 1.2, 'color': '#FFF5E6', 'furniture': True},
    {'name': 'Study', 'min_area': 8, 'ideal_ratio': 1.1, 'color': '#F0E6FF', 'furniture': True},
]

def generate_layout(plot_width, plot_height, rooms):
    """Generate a realistic floor plan using BSP partitioning."""
    wall = 0.25   # exterior wall thickness
    margin = wall + 0.1

    uw = plot_width  - 2 * margin
    uh = plot_height - 2 * margin

    # Assign room types in a sensible order
    type_order = [
        'Living Room', 'Master Bedroom', 'Kitchen',
        'Bedroom', 'Bathroom', 'Dining Room', 'Study',
        'Bathroom', 'Bedroom', 'Bedroom',
        'Bathroom', 'Study', 'Dining Room', 'Bedroom', 'Bathroom',
        'Bedroom', 'Study', 'Bathroom', 'Bedroom', 'Bedroom',
    ]
    type_map = {rt['name']: rt for rt in ROOM_TYPES}

    # BSP: recursively split the usable rectangle into `rooms` cells
    cells = _bsp_split(margin, margin, uw, uh, rooms)

    layout = []
    for i, (cx, cy, cw, ch) in enumerate(cells):
        name = type_order[i % len(type_order)]
        rt   = type_map[name]
        layout.append({
            'x': round(cx, 3), 'y': round(cy, 3),
            'width':  round(cw, 3), 'height': round(ch, 3),
            'type':  name,
            'color': rt['color'],
            'area':  round(cw * ch, 2),
            'doors': [], 'windows': [],
        })

    _add_doors_and_windows(layout)
    return layout


def _bsp_split(x, y, w, h, n):
    """
    Recursively split rectangle (x,y,w,h) into n cells using BSP.
    Returns list of (x, y, w, h) tuples that tile the rectangle exactly.
    """
    if n == 1:
        return [(x, y, w, h)]

    # Decide split direction: prefer to cut the longer axis,
    # but add slight randomness so plans vary.
    split_h = (w >= h)          # True → vertical cut (left/right)
    if random.random() < 0.25:  # 25 % chance to flip
        split_h = not split_h

    # How many rooms go in the first partition
    n1 = max(1, n // 2 + random.randint(-1, 1))
    n1 = min(n1, n - 1)
    n2 = n - n1

    # Split ratio — biased toward the room-count ratio, with noise
    ratio = n1 / n
    ratio = max(0.30, min(0.70, ratio + random.uniform(-0.08, 0.08)))

    min_dim = 2.5   # minimum room dimension in metres

    if split_h:
        w1 = max(min_dim, w * ratio)
        w2 = w - w1
        if w2 < min_dim:
            w1, w2 = w - min_dim, min_dim
        return (_bsp_split(x,      y, w1, h, n1) +
                _bsp_split(x + w1, y, w2, h, n2))
    else:
        h1 = max(min_dim, h * ratio)
        h2 = h - h1
        if h2 < min_dim:
            h1, h2 = h - min_dim, min_dim
        return (_bsp_split(x, y,      w, h1, n1) +
                _bsp_split(x, y + h1, w, h2, n2))


def _add_doors_and_windows(layout):
    """Add doors and windows to rooms"""
    for i, room in enumerate(layout):
        x, y, w, h = room['x'], room['y'], room['width'], room['height']
        
        # Add door (typically on one wall)
        if room['type'] != 'Corridor':
            # Place door on the wall closest to corridor or entrance
            door_width = 0.9
            door_x = x + w / 2 - door_width / 2
            door_y = y
            room['doors'].append({'x': door_x, 'y': door_y, 'width': door_width, 'orientation': 'bottom'})
        
        # Add windows (on exterior walls)
        if w > 3:  # Window on horizontal wall
            window_width = min(1.5, w * 0.3)
            window_x = x + w / 2 - window_width / 2
            room['windows'].append({'x': window_x, 'y': y + h, 'width': window_width, 'orientation': 'top'})
        
        if h > 3:  # Window on vertical wall
            window_height = min(1.5, h * 0.3)
            window_y = y + h / 2 - window_height / 2
            room['windows'].append({'x': x + w, 'y': window_y, 'height': window_height, 'orientation': 'right'})


def save_layout_image(layout, plot_width, plot_height):
    """Render a professional architectural floor plan."""
    import os
    static_dir = os.path.join(os.path.dirname(__file__), 'static')
    os.makedirs(static_dir, exist_ok=True)

    # ── canvas ────────────────────────────────────────────────────────────────
    fig, ax = plt.subplots(figsize=(18, 16))
    fig.patch.set_facecolor('#F5F0E8')   # warm parchment background

    pad = 3.5
    ax.set_xlim(-pad, plot_width  + pad)
    ax.set_ylim(-pad, plot_height + pad)
    ax.set_aspect('equal', adjustable='box')
    ax.axis('off')

    # ── outer plot boundary (grass / site) ────────────────────────────────────
    site = Rectangle((-0.6, -0.6), plot_width + 1.2, plot_height + 1.2,
                     linewidth=2.5, edgecolor='#5D8A3C',
                     facecolor='#D4E8C2', zorder=0)
    ax.add_patch(site)

    # ── exterior wall (solid thick band) ─────────────────────────────────────
    WT = 0.30   # wall thickness
    ax.add_patch(Rectangle((0, 0), plot_width, plot_height,
                            linewidth=0, facecolor='#3A3A3A', zorder=1))
    ax.add_patch(Rectangle((WT, WT),
                            plot_width - 2*WT, plot_height - 2*WT,
                            linewidth=0, facecolor='#FAFAF8', zorder=2))

    # ── entrance gate (bottom-centre of the building) ─────────────────────────
    gate_w   = min(2.4, plot_width * 0.18)
    gate_x   = plot_width / 2 - gate_w / 2
    gate_y   = 0          # sits on the bottom wall

    # clear the wall gap for the gate
    ax.add_patch(Rectangle((gate_x, -0.05), gate_w, WT + 0.1,
                            linewidth=0, facecolor='#FAFAF8', zorder=3))

    # gate pillars
    pillar_w = 0.28
    pillar_h = 0.55
    for px in [gate_x - pillar_w, gate_x + gate_w]:
        ax.add_patch(Rectangle((px, -pillar_h + WT),
                                pillar_w, pillar_h,
                                linewidth=1.5, edgecolor='#555',
                                facecolor='#B0A090', zorder=6))
        # pillar cap
        ax.add_patch(Rectangle((px - 0.04, -pillar_h + WT + pillar_h - 0.08),
                                pillar_w + 0.08, 0.10,
                                linewidth=0, facecolor='#888070', zorder=7))

    # gate doors (two leaves, shown open at 60°)
    leaf_w = gate_w / 2 - 0.05
    for side, sign in [('left', 1), ('right', -1)]:
        hinge_x = gate_x if side == 'left' else gate_x + gate_w
        # door leaf as a thin rectangle rotated
        import math
        angle_deg = 60 * sign
        angle_rad = math.radians(angle_deg)
        # end point of the leaf
        ex = hinge_x + leaf_w * math.cos(angle_rad)
        ey = WT / 2  + leaf_w * math.sin(abs(angle_rad))
        ax.plot([hinge_x, ex], [WT / 2, ey],
                linewidth=4, color='#8B5E3C', solid_capstyle='round', zorder=6)
        # swing arc (dashed)
        theta1, theta2 = (0, 60) if side == 'left' else (120, 180)
        ax.add_patch(Arc((hinge_x, WT / 2), leaf_w * 2, leaf_w * 2,
                         angle=0, theta1=theta1, theta2=theta2,
                         linewidth=1, color='#999', linestyle='--', zorder=5))

    # "ENTRANCE" label below gate
    ax.text(plot_width / 2, -0.55, '▲  ENTRANCE',
            ha='center', va='top', fontsize=9, fontweight='bold',
            color='#3A3A3A', family='monospace', zorder=8)

    # driveway / path from gate to site edge
    path_w = gate_w + 0.6
    ax.add_patch(Rectangle((plot_width / 2 - path_w / 2, -0.6),
                            path_w, 0.6,
                            linewidth=0, facecolor='#C8BEB0', zorder=1))
    # path edge lines
    for sx in [plot_width / 2 - path_w / 2, plot_width / 2 + path_w / 2]:
        ax.plot([sx, sx], [-0.6, 0],
                linewidth=1.2, color='#A09080', linestyle='--', zorder=2)

    # ── rooms ─────────────────────────────────────────────────────────────────
    IW = 0.12   # interior wall half-thickness

    for room in layout:
        rx, ry, rw, rh = room['x'], room['y'], room['width'], room['height']

        # room fill
        ax.add_patch(Rectangle((rx, ry), rw, rh,
                                linewidth=0, facecolor=room['color'],
                                alpha=0.55, zorder=3))

        # interior walls (four sides)
        for wx, wy, ww, wh in [
            (rx,        ry - IW,      rw,  IW*2),   # bottom
            (rx,        ry+rh - IW,   rw,  IW*2),   # top
            (rx - IW,   ry,           IW*2, rh),     # left
            (rx+rw-IW,  ry,           IW*2, rh),     # right
        ]:
            ax.add_patch(Rectangle((wx, wy), ww, wh,
                                   linewidth=0, facecolor='#2E2E2E', zorder=4))

        # subtle floor texture (fine cross-hatch lines)
        hatch_gap = max(0.6, min(rw, rh) * 0.25)
        for lx in np.arange(rx + hatch_gap, rx + rw, hatch_gap):
            ax.plot([lx, lx], [ry, ry + rh],
                    color='#00000010', linewidth=0.4, zorder=3)
        for ly in np.arange(ry + hatch_gap, ry + rh, hatch_gap):
            ax.plot([rx, rx + rw], [ly, ly],
                    color='#00000010', linewidth=0.4, zorder=3)

        # room label
        cx, cy = rx + rw / 2, ry + rh / 2
        fs = min(11, max(7, int(min(rw, rh) * 0.65)))

        # semi-transparent label background
        ax.text(cx, cy + rh * 0.09, room['type'],
                ha='center', va='center', fontsize=fs,
                fontweight='bold', color='#1A1A1A', zorder=11,
                bbox=dict(boxstyle='round,pad=0.15',
                          facecolor='white', edgecolor='none', alpha=0.6))
        ax.text(cx, cy - rh * 0.09, f"{room['area']:.1f} m²",
                ha='center', va='center', fontsize=fs - 2,
                color='#555555', style='italic', zorder=11)

        # doors & windows
        for door in room.get('doors', []):
            _draw_door(ax, door)
        for window in room.get('windows', []):
            _draw_window(ax, window)

        # furniture
        if room['type'] not in ('Corridor',):
            _add_furniture(ax, room)

    # ── dimension lines ───────────────────────────────────────────────────────
    _draw_dimension_line(ax,  0,            -1.2,
                              plot_width,   -1.2,
                              f'{plot_width:.1f} m', 'horizontal')
    _draw_dimension_line(ax, -1.2,           0,
                             -1.2,           plot_height,
                              f'{plot_height:.1f} m', 'vertical')

    # ── annotations ───────────────────────────────────────────────────────────
    num_rooms = len([r for r in layout if r['type'] != 'Corridor'])
    _draw_title_block(ax, plot_width, plot_height, num_rooms)
    _draw_north_arrow(ax, plot_width + 1.8, plot_height - 1.0)
    _draw_scale_bar(ax, 0, -2.2, 4)
    _draw_grid_references(ax, plot_width, plot_height)

    # ── border frame (drawing border) ─────────────────────────────────────────
    for lw, col, off in [(6, '#2C2C2C', 0.05), (2, '#888', 0.25)]:
        bx0, by0 = -pad + off, -pad + off
        bx1, by1 = plot_width + pad - off, plot_height + pad - off
        ax.add_patch(Rectangle((bx0, by0), bx1 - bx0, by1 - by0,
                                linewidth=lw, edgecolor=col,
                                facecolor='none', zorder=20))

    plt.tight_layout(pad=0.3)
    output_path = os.path.join(static_dir, 'layout.png')
    plt.savefig(output_path, dpi=300, bbox_inches='tight',
                facecolor='#F5F0E8', edgecolor='none')
    plt.close()
    print(f"Layout saved to: {output_path}")


def _draw_door(ax, door):
    """Draw door with swing arc"""
    door_x, door_y, door_w = door['x'], door['y'], door['width']
    
    door_gap = Rectangle((door_x, door_y - 0.075), door_w, 0.15,
                        linewidth=0, facecolor='white', zorder=5)
    ax.add_patch(door_gap)
    
    arc = Arc((door_x, door_y), door_w * 2, door_w * 2,
             angle=0, theta1=0, theta2=90,
             linewidth=1.2, color='#333333', linestyle='--', zorder=6)
    ax.add_patch(arc)
    
    door_line = Line2D([door_x, door_x + door_w], [door_y, door_y],
                      linewidth=2.5, color='#8B4513', zorder=6)
    ax.add_line(door_line)
    
    handle = Circle((door_x + door_w * 0.9, door_y), 0.08, color='#666666', zorder=7)
    ax.add_patch(handle)


def _draw_window(ax, window):
    """Draw window"""
    if window['orientation'] == 'top':
        win_x, win_y, win_w = window['x'], window['y'], window['width']
        ax.plot([win_x, win_x + win_w], [win_y, win_y],
               linewidth=4, color='#4A90E2', zorder=7)
        ax.plot([win_x, win_x + win_w], [win_y - 0.08, win_y - 0.08],
               linewidth=4, color='#4A90E2', zorder=7)
        for i in range(1, 2):
            pane_x = win_x + (win_w / 2) * i
            ax.plot([pane_x, pane_x], [win_y - 0.08, win_y],
                   linewidth=1, color='#4A90E2', zorder=7)
    elif window['orientation'] == 'right':
        win_x, win_y, win_h = window['x'], window['y'], window['height']
        ax.plot([win_x, win_x], [win_y, win_y + win_h],
               linewidth=4, color='#4A90E2', zorder=7)
        ax.plot([win_x - 0.08, win_x - 0.08], [win_y, win_y + win_h],
               linewidth=4, color='#4A90E2', zorder=7)
        for i in range(1, 2):
            pane_y = win_y + (win_h / 2) * i
            ax.plot([win_x - 0.08, win_x], [pane_y, pane_y],
                   linewidth=1, color='#4A90E2', zorder=7)


def _add_furniture(ax, room):
    """Add furniture based on room type"""
    x, y, w, h = room['x'], room['y'], room['width'], room['height']
    room_type = room['type']
    margin = 0.3
    
    if 'Living Room' in room_type:
        sofa_w, sofa_h = min(2.0, w * 0.4), 0.8
        ax.add_patch(Rectangle((x + margin, y + margin), sofa_w, sofa_h, 
                              facecolor='#8B7355', edgecolor='#654321', linewidth=1.5, zorder=8))
        table_size = min(1.0, w * 0.2)
        ax.add_patch(Rectangle((x + w/2 - table_size/2, y + h/2 - table_size/2), table_size, table_size,
                              facecolor='#D2691E', edgecolor='#8B4513', linewidth=1.5, zorder=8))
    
    elif 'Bedroom' in room_type:
        bed_w, bed_h = min(1.8, w * 0.5), min(2.0, h * 0.5)
        bed_x, bed_y = x + w - bed_w - margin, y + h/2 - bed_h/2
        ax.add_patch(Rectangle((bed_x, bed_y), bed_w, bed_h,
                              facecolor='#B0C4DE', edgecolor='#4682B4', linewidth=1.5, zorder=8))
        ax.add_patch(Rectangle((bed_x, bed_y + bed_h - 0.4), bed_w, 0.3,
                              facecolor='#E6E6FA', edgecolor='#4682B4', linewidth=1, zorder=8))
        night_size = 0.5
        ax.add_patch(Rectangle((bed_x - night_size - 0.2, bed_y + bed_h - night_size), 
                              night_size, night_size,
                              facecolor='#8B7355', edgecolor='#654321', linewidth=1.5, zorder=8))
    
    elif 'Kitchen' in room_type:
        counter_w, counter_d = min(2.5, w * 0.6), 0.6
        ax.add_patch(Rectangle((x + margin, y + margin), counter_w, counter_d,
                              facecolor='#A9A9A9', edgecolor='#696969', linewidth=1.5, zorder=8))
        ax.add_patch(Rectangle((x + margin, y + margin), counter_d, min(2.0, h * 0.5),
                              facecolor='#A9A9A9', edgecolor='#696969', linewidth=1.5, zorder=8))
        ax.add_patch(Circle((x + margin + counter_w/2, y + margin + counter_d/2), 0.2, 
                           facecolor='#C0C0C0', edgecolor='#808080', linewidth=1, zorder=9))
    
    elif 'Bathroom' in room_type:
        toilet_x, toilet_y = x + margin, y + margin
        ax.add_patch(Circle((toilet_x + 0.3, toilet_y + 0.3), 0.25,
                           facecolor='white', edgecolor='#666666', linewidth=1.5, zorder=8))
        ax.add_patch(Rectangle((toilet_x + 0.15, toilet_y + 0.5), 0.3, 0.4,
                              facecolor='white', edgecolor='#666666', linewidth=1.5, zorder=8))
        ax.add_patch(Circle((x + w - margin - 0.5, y + margin + 0.3), 0.2, 
                           facecolor='white', edgecolor='#666666', linewidth=1.5, zorder=8))
        if h > 2:
            tub_w, tub_h = min(1.5, w * 0.6), 0.7
            ax.add_patch(Rectangle((x + margin, y + h - tub_h - margin), tub_w, tub_h,
                                  facecolor='#E0FFFF', edgecolor='#666666', linewidth=1.5, zorder=8))
    
    elif 'Dining' in room_type:
        table_w, table_h = min(1.5, w * 0.5), min(2.0, h * 0.5)
        table_x, table_y = x + w/2 - table_w/2, y + h/2 - table_h/2
        ax.add_patch(Rectangle((table_x, table_y), table_w, table_h,
                              facecolor='#D2691E', edgecolor='#8B4513', linewidth=1.5, zorder=8))
        for chair_x, chair_y in [(table_x + table_w/2, table_y - 0.3), (table_x + table_w/2, table_y + table_h + 0.3),
                                 (table_x - 0.3, table_y + table_h/2), (table_x + table_w + 0.3, table_y + table_h/2)]:
            ax.add_patch(Circle((chair_x, chair_y), 0.2, facecolor='#8B7355',
                               edgecolor='#654321', linewidth=1, zorder=8))
    
    elif 'Study' in room_type:
        desk_w, desk_h = min(1.5, w * 0.5), 0.7
        ax.add_patch(Rectangle((x + margin, y + h - desk_h - margin), desk_w, desk_h,
                              facecolor='#8B7355', edgecolor='#654321', linewidth=1.5, zorder=8))
        ax.add_patch(Circle((x + margin + desk_w/2, y + h - desk_h - margin - 0.4), 0.25,
                           facecolor='#696969', edgecolor='#404040', linewidth=1, zorder=8))
        shelf_w, shelf_h = 0.4, min(2.0, h * 0.6)
        ax.add_patch(Rectangle((x + w - shelf_w - margin, y + margin), shelf_w, shelf_h,
                              facecolor='#8B7355', edgecolor='#654321', linewidth=1.5, zorder=8))


def _add_furniture(ax, room):
    """Add detailed, realistic furniture for each room type"""
    x, y, w, h = room['x'], room['y'], room['width'], room['height']
    room_type = room['type']
    m = 0.3  # wall margin

    if 'Living Room' in room_type:
        # Sofa along bottom wall
        sofa_w = min(2.4, w * 0.55)
        sofa_h = 0.85
        sofa_x = x + w / 2 - sofa_w / 2
        sofa_y = y + m
        ax.add_patch(Rectangle((sofa_x, sofa_y), sofa_w, sofa_h,
                               facecolor='#8B7355', edgecolor='#5C4033', linewidth=1.5, zorder=8))
        # Sofa back cushion line
        ax.plot([sofa_x, sofa_x + sofa_w], [sofa_y + sofa_h - 0.2, sofa_y + sofa_h - 0.2],
                color='#5C4033', linewidth=1, zorder=9)
        # Sofa armrests
        ax.add_patch(Rectangle((sofa_x, sofa_y), 0.2, sofa_h,
                               facecolor='#7A6245', edgecolor='#5C4033', linewidth=1, zorder=9))
        ax.add_patch(Rectangle((sofa_x + sofa_w - 0.2, sofa_y), 0.2, sofa_h,
                               facecolor='#7A6245', edgecolor='#5C4033', linewidth=1, zorder=9))

        # Coffee table in center
        ct_w, ct_h = min(1.2, w * 0.28), min(0.7, h * 0.15)
        ct_x = x + w / 2 - ct_w / 2
        ct_y = sofa_y + sofa_h + 0.3
        ax.add_patch(Rectangle((ct_x, ct_y), ct_w, ct_h,
                               facecolor='#D2A679', edgecolor='#8B4513', linewidth=1.5, zorder=8))
        # Table legs (dots at corners)
        for lx, ly in [(ct_x + 0.1, ct_y + 0.1), (ct_x + ct_w - 0.1, ct_y + 0.1),
                       (ct_x + 0.1, ct_y + ct_h - 0.1), (ct_x + ct_w - 0.1, ct_y + ct_h - 0.1)]:
            ax.add_patch(Circle((lx, ly), 0.06, facecolor='#8B4513', zorder=9))

        # TV unit on opposite wall
        tv_w = min(1.8, w * 0.45)
        tv_h = 0.4
        tv_x = x + w / 2 - tv_w / 2
        tv_y = y + h - tv_h - m
        ax.add_patch(Rectangle((tv_x, tv_y), tv_w, tv_h,
                               facecolor='#555555', edgecolor='#333333', linewidth=1.5, zorder=8))
        # TV screen
        ax.add_patch(Rectangle((tv_x + 0.1, tv_y + 0.05), tv_w - 0.2, tv_h - 0.15,
                               facecolor='#1a1a2e', edgecolor='#333333', linewidth=1, zorder=9))

        # Side lamp table (left wall)
        lamp_size = 0.4
        ax.add_patch(Circle((x + m + lamp_size / 2, sofa_y + sofa_h / 2), lamp_size / 2,
                            facecolor='#C8A96E', edgecolor='#8B6914', linewidth=1.5, zorder=8))

        # Armchair (right side)
        ac_size = min(0.9, w * 0.2)
        ac_x = x + w - ac_size - m
        ac_y = ct_y
        ax.add_patch(Rectangle((ac_x, ac_y), ac_size, ac_size,
                               facecolor='#9B7B5B', edgecolor='#5C4033', linewidth=1.5, zorder=8))
        ax.plot([ac_x, ac_x + ac_size], [ac_y + ac_size - 0.18, ac_y + ac_size - 0.18],
                color='#5C4033', linewidth=1, zorder=9)

        # Plant (corner)
        ax.add_patch(Circle((x + m + 0.25, y + h - m - 0.25), 0.25,
                            facecolor='#4CAF50', edgecolor='#2E7D32', linewidth=1.5, zorder=8))
        ax.add_patch(Rectangle((x + m + 0.1, y + h - m - 0.5), 0.3, 0.25,
                               facecolor='#8B6914', edgecolor='#5C4033', linewidth=1, zorder=8))

    elif 'Bedroom' in room_type:
        # Bed centered on one wall
        bed_w = min(1.8, w * 0.55)
        bed_h = min(2.1, h * 0.5)
        bed_x = x + w / 2 - bed_w / 2
        bed_y = y + h - bed_h - m
        # Bed frame
        ax.add_patch(Rectangle((bed_x, bed_y), bed_w, bed_h,
                               facecolor='#C8B89A', edgecolor='#8B6914', linewidth=2, zorder=8))
        # Mattress
        ax.add_patch(Rectangle((bed_x + 0.1, bed_y + 0.1), bed_w - 0.2, bed_h - 0.3,
                               facecolor='#F0EAD6', edgecolor='#C8B89A', linewidth=1, zorder=9))
        # Headboard
        ax.add_patch(Rectangle((bed_x, bed_y + bed_h - 0.35), bed_w, 0.35,
                               facecolor='#8B6914', edgecolor='#5C4033', linewidth=2, zorder=9))
        # Pillows
        p_w = bed_w / 2 - 0.15
        for i in range(2):
            ax.add_patch(Rectangle((bed_x + 0.1 + i * (p_w + 0.1), bed_y + bed_h - 0.65),
                                   p_w, 0.25, facecolor='#E6E6FA', edgecolor='#9999CC', linewidth=1, zorder=10))
        # Blanket fold line
        ax.plot([bed_x + 0.1, bed_x + bed_w - 0.1],
                [bed_y + bed_h * 0.45, bed_y + bed_h * 0.45],
                color='#C8B89A', linewidth=1.5, linestyle='--', zorder=10)

        # Nightstands both sides
        ns = 0.5
        for ns_x in [bed_x - ns - 0.15, bed_x + bed_w + 0.15]:
            ax.add_patch(Rectangle((ns_x, bed_y + bed_h - ns - 0.1), ns, ns,
                                   facecolor='#A0785A', edgecolor='#5C4033', linewidth=1.5, zorder=8))
            # Lamp on nightstand
            ax.add_patch(Circle((ns_x + ns / 2, bed_y + bed_h - 0.1 - ns / 2), 0.12,
                                facecolor='#FFD700', edgecolor='#B8860B', linewidth=1, zorder=9))

        # Wardrobe along opposite wall
        ward_w = min(2.0, w * 0.6)
        ward_h = 0.55
        ward_x = x + w / 2 - ward_w / 2
        ax.add_patch(Rectangle((ward_x, y + m), ward_w, ward_h,
                               facecolor='#D2B48C', edgecolor='#8B6914', linewidth=2, zorder=8))
        # Wardrobe doors
        num_doors = 3
        door_w = ward_w / num_doors
        for i in range(num_doors):
            ax.plot([ward_x + door_w * i, ward_x + door_w * i], [y + m, y + m + ward_h],
                    color='#8B6914', linewidth=1, zorder=9)
        # Handles
        for i in range(num_doors):
            ax.add_patch(Circle((ward_x + door_w * i + door_w * 0.75, y + m + ward_h / 2),
                                0.05, facecolor='#888', zorder=10))

        # Dressing table + mirror
        dt_w, dt_h = min(1.0, w * 0.3), 0.45
        dt_x = x + m
        dt_y = y + m + ward_h + 0.2
        ax.add_patch(Rectangle((dt_x, dt_y), dt_w, dt_h,
                               facecolor='#C8A96E', edgecolor='#8B4513', linewidth=1.5, zorder=8))
        # Mirror above dressing table
        ax.add_patch(Rectangle((dt_x + dt_w * 0.1, dt_y + dt_h), dt_w * 0.8, 0.6,
                               facecolor='#B0E0E6', edgecolor='#888', linewidth=1.5, zorder=8))

        # Chair at dressing table
        ax.add_patch(Circle((dt_x + dt_w / 2, dt_y - 0.35), 0.22,
                            facecolor='#9B7B5B', edgecolor='#5C4033', linewidth=1.5, zorder=8))

    elif 'Kitchen' in room_type:
        counter_d = 0.6

        # Bottom counter (full width)
        bot_w = w - 2 * m
        ax.add_patch(Rectangle((x + m, y + m), bot_w, counter_d,
                               facecolor='#B0B0B0', edgecolor='#696969', linewidth=2, zorder=8))
        # Counter top line
        ax.plot([x + m, x + m + bot_w], [y + m + counter_d, y + m + counter_d],
                color='#555', linewidth=1, zorder=9)

        # Sink (double basin)
        sink_x = x + m + bot_w * 0.55
        sink_y = y + m + counter_d / 2
        for offset in [-0.22, 0.22]:
            ax.add_patch(Rectangle((sink_x + offset - 0.18, sink_y - 0.15), 0.36, 0.3,
                                   facecolor='#D0D0D0', edgecolor='#888', linewidth=1.5, zorder=9))
        # Tap
        ax.plot([sink_x, sink_x], [sink_y - 0.05, sink_y + 0.2],
                color='#888', linewidth=2.5, zorder=10)

        # Stove / hob (4 burners)
        stove_x = x + m + 0.2
        stove_y = y + m + 0.05
        ax.add_patch(Rectangle((stove_x, stove_y), 0.9, counter_d - 0.1,
                               facecolor='#888', edgecolor='#555', linewidth=1.5, zorder=9))
        for bx, by in [(stove_x + 0.2, stove_y + 0.15), (stove_x + 0.2, stove_y + 0.38),
                       (stove_x + 0.65, stove_y + 0.15), (stove_x + 0.65, stove_y + 0.38)]:
            ax.add_patch(Circle((bx, by), 0.1, facecolor='#555', edgecolor='#333', linewidth=1, zorder=10))

        # Left wall counter (vertical)
        left_h = min(h * 0.5, 2.0)
        ax.add_patch(Rectangle((x + m, y + m + counter_d), counter_d, left_h,
                               facecolor='#B0B0B0', edgecolor='#696969', linewidth=2, zorder=8))

        # Refrigerator (top-left corner)
        fridge_w, fridge_h = 0.7, 0.75
        ax.add_patch(Rectangle((x + m + counter_d + 0.1, y + h - fridge_h - m), fridge_w, fridge_h,
                               facecolor='#E8E8E8', edgecolor='#999', linewidth=2, zorder=8))
        ax.plot([x + m + counter_d + 0.1 + fridge_w / 2,
                 x + m + counter_d + 0.1 + fridge_w / 2],
                [y + h - fridge_h - m, y + h - m],
                color='#999', linewidth=1, zorder=9)
        # Fridge handle
        ax.plot([x + m + counter_d + 0.25, x + m + counter_d + 0.45],
                [y + h - m - 0.35, y + h - m - 0.35],
                color='#888', linewidth=2.5, zorder=10)

        # Kitchen island / small table (if room is wide enough)
        if w > 4:
            isl_w, isl_h = min(1.2, w * 0.25), 0.6
            isl_x = x + w / 2 - isl_w / 2
            isl_y = y + h / 2 - isl_h / 2
            ax.add_patch(Rectangle((isl_x, isl_y), isl_w, isl_h,
                                   facecolor='#C8A96E', edgecolor='#8B4513', linewidth=1.5, zorder=8))
            # Stools
            for sx, sy in [(isl_x + isl_w / 2, isl_y - 0.3), (isl_x + isl_w / 2, isl_y + isl_h + 0.3)]:
                ax.add_patch(Circle((sx, sy), 0.18, facecolor='#9B7B5B',
                                   edgecolor='#5C4033', linewidth=1, zorder=8))

    elif 'Bathroom' in room_type:
        # Toilet (top-right corner)
        t_x = x + w - m - 0.55
        t_y = y + h - m - 0.9
        # Cistern
        ax.add_patch(Rectangle((t_x, t_y + 0.55), 0.45, 0.35,
                               facecolor='#F0F0F0', edgecolor='#999', linewidth=1.5, zorder=8))
        # Bowl (oval)
        ax.add_patch(patches.Ellipse((t_x + 0.225, t_y + 0.28), 0.42, 0.52,
                                     facecolor='white', edgecolor='#999', linewidth=1.5, zorder=8))
        # Seat
        ax.add_patch(patches.Ellipse((t_x + 0.225, t_y + 0.28), 0.38, 0.46,
                                     facecolor='#F5F5F5', edgecolor='#bbb', linewidth=1, zorder=9))

        # Washbasin (top-left)
        basin_x = x + m
        basin_y = y + h - m - 0.55
        ax.add_patch(Rectangle((basin_x, basin_y), 0.55, 0.5,
                               facecolor='white', edgecolor='#999', linewidth=1.5, zorder=8))
        ax.add_patch(patches.Ellipse((basin_x + 0.275, basin_y + 0.25), 0.35, 0.3,
                                     facecolor='#E8E8E8', edgecolor='#bbb', linewidth=1, zorder=9))
        # Tap
        ax.plot([basin_x + 0.275, basin_x + 0.275], [basin_y + 0.25, basin_y + 0.45],
                color='#888', linewidth=2.5, zorder=10)

        # Mirror above basin
        ax.add_patch(Rectangle((basin_x, basin_y + 0.52), 0.55, 0.5,
                               facecolor='#B0E0E6', edgecolor='#888', linewidth=1.5, zorder=8))

        # Bathtub / shower (bottom wall)
        tub_w = min(w - 2 * m, 1.6)
        tub_h = min(0.85, h * 0.35)
        tub_x = x + w / 2 - tub_w / 2
        tub_y = y + m
        ax.add_patch(Rectangle((tub_x, tub_y), tub_w, tub_h,
                               facecolor='#E0F7FA', edgecolor='#80DEEA', linewidth=2, zorder=8))
        # Inner tub
        ax.add_patch(Rectangle((tub_x + 0.1, tub_y + 0.1), tub_w - 0.2, tub_h - 0.2,
                               facecolor='#B2EBF2', edgecolor='#80DEEA', linewidth=1, zorder=9))
        # Shower head
        ax.add_patch(Circle((tub_x + tub_w - 0.2, tub_y + tub_h - 0.2), 0.12,
                            facecolor='#888', edgecolor='#555', linewidth=1, zorder=10))

        # Towel rail
        ax.plot([x + m, x + m + 0.5], [basin_y - 0.15, basin_y - 0.15],
                color='#888', linewidth=3, zorder=8)

    elif 'Dining' in room_type:
        # Dining table (rectangular, centered)
        tbl_w = min(1.8, w * 0.55)
        tbl_h = min(1.0, h * 0.4)
        tbl_x = x + w / 2 - tbl_w / 2
        tbl_y = y + h / 2 - tbl_h / 2
        ax.add_patch(Rectangle((tbl_x, tbl_y), tbl_w, tbl_h,
                               facecolor='#C8A96E', edgecolor='#8B4513', linewidth=2, zorder=8))
        # Table grain lines
        for i in range(1, 4):
            ax.plot([tbl_x + tbl_w * i / 4, tbl_x + tbl_w * i / 4], [tbl_y, tbl_y + tbl_h],
                    color='#A0784A', linewidth=0.5, zorder=9)

        # Chairs — 2 per long side, 1 per short side
        chair_r = 0.22
        chairs = [
            # Bottom side
            (tbl_x + tbl_w * 0.25, tbl_y - 0.35),
            (tbl_x + tbl_w * 0.75, tbl_y - 0.35),
            # Top side
            (tbl_x + tbl_w * 0.25, tbl_y + tbl_h + 0.35),
            (tbl_x + tbl_w * 0.75, tbl_y + tbl_h + 0.35),
            # Left
            (tbl_x - 0.35, tbl_y + tbl_h / 2),
            # Right
            (tbl_x + tbl_w + 0.35, tbl_y + tbl_h / 2),
        ]
        for cx, cy in chairs:
            ax.add_patch(Circle((cx, cy), chair_r, facecolor='#9B7B5B',
                               edgecolor='#5C4033', linewidth=1.5, zorder=8))
            # Chair back arc
            ax.add_patch(Arc((cx, cy), chair_r * 2.2, chair_r * 2.2,
                            angle=0, theta1=30, theta2=150,
                            linewidth=2, color='#5C4033', zorder=9))

        # Sideboard / buffet along one wall
        buf_w = min(1.6, w * 0.5)
        buf_h = 0.4
        buf_x = x + w / 2 - buf_w / 2
        ax.add_patch(Rectangle((buf_x, y + m), buf_w, buf_h,
                               facecolor='#A0785A', edgecolor='#5C4033', linewidth=1.5, zorder=8))
        # Buffet doors
        ax.plot([buf_x + buf_w / 2, buf_x + buf_w / 2], [y + m, y + m + buf_h],
                color='#5C4033', linewidth=1, zorder=9)
        # Handles
        for hx in [buf_x + buf_w * 0.25, buf_x + buf_w * 0.75]:
            ax.add_patch(Circle((hx, y + m + buf_h / 2), 0.05, facecolor='#888', zorder=10))

        # Pendant light (circle above table center)
        ax.add_patch(Circle((tbl_x + tbl_w / 2, tbl_y + tbl_h / 2), 0.18,
                            facecolor='#FFD700', edgecolor='#B8860B', linewidth=1.5, zorder=8, alpha=0.7))

    elif 'Study' in room_type:
        # L-shaped desk (corner)
        desk_w = min(1.8, w * 0.55)
        desk_h = 0.65
        desk_x = x + m
        desk_y = y + h - desk_h - m
        # Main desk surface
        ax.add_patch(Rectangle((desk_x, desk_y), desk_w, desk_h,
                               facecolor='#C8A96E', edgecolor='#8B4513', linewidth=1.5, zorder=8))
        # Return (side extension)
        ret_w, ret_h = 0.65, min(1.2, h * 0.3)
        ax.add_patch(Rectangle((desk_x + desk_w - ret_w, desk_y - ret_h), ret_w, ret_h,
                               facecolor='#C8A96E', edgecolor='#8B4513', linewidth=1.5, zorder=8))

        # Monitor
        ax.add_patch(Rectangle((desk_x + desk_w * 0.3, desk_y + 0.1), 0.5, 0.35,
                               facecolor='#1a1a2e', edgecolor='#333', linewidth=1.5, zorder=9))
        # Monitor stand
        ax.plot([desk_x + desk_w * 0.3 + 0.25, desk_x + desk_w * 0.3 + 0.25],
                [desk_y + 0.1, desk_y], color='#555', linewidth=2, zorder=9)

        # Keyboard
        ax.add_patch(Rectangle((desk_x + desk_w * 0.2, desk_y + 0.05), 0.55, 0.12,
                               facecolor='#D0D0D0', edgecolor='#999', linewidth=1, zorder=9))

        # Office chair
        chair_x = desk_x + desk_w * 0.4
        chair_y = desk_y - 0.55
        ax.add_patch(Circle((chair_x, chair_y), 0.28,
                            facecolor='#555', edgecolor='#333', linewidth=1.5, zorder=8))
        # Chair wheels (5 points)
        import math
        for angle in range(0, 360, 72):
            wx = chair_x + 0.35 * math.cos(math.radians(angle))
            wy = chair_y + 0.35 * math.sin(math.radians(angle))
            ax.add_patch(Circle((wx, wy), 0.05, facecolor='#333', zorder=9))

        # Bookshelf (full height, right wall)
        shelf_w = 0.4
        shelf_h = min(h - 2 * m, 2.5)
        shelf_x = x + w - shelf_w - m
        shelf_y = y + m
        ax.add_patch(Rectangle((shelf_x, shelf_y), shelf_w, shelf_h,
                               facecolor='#A0785A', edgecolor='#5C4033', linewidth=2, zorder=8))
        # Shelf dividers
        num_shelves = 5
        for i in range(1, num_shelves):
            sy = shelf_y + (shelf_h / num_shelves) * i
            ax.plot([shelf_x, shelf_x + shelf_w], [sy, sy],
                    color='#5C4033', linewidth=1, zorder=9)
        # Books (colored rectangles on shelves)
        book_colors = ['#E74C3C', '#3498DB', '#2ECC71', '#F39C12', '#9B59B6']
        for i in range(num_shelves - 1):
            sy = shelf_y + (shelf_h / num_shelves) * i + 0.05
            bx = shelf_x + 0.03
            for j, bc in enumerate(book_colors[:3]):
                ax.add_patch(Rectangle((bx + j * 0.1, sy), 0.08,
                                       shelf_h / num_shelves - 0.1,
                                       facecolor=bc, edgecolor='none', zorder=10))

        # Filing cabinet
        fc_w, fc_h = 0.45, 0.6
        ax.add_patch(Rectangle((x + m, y + m), fc_w, fc_h,
                               facecolor='#B0B0B0', edgecolor='#888', linewidth=1.5, zorder=8))
        for i in range(1, 3):
            ax.plot([x + m, x + m + fc_w], [y + m + fc_h * i / 3, y + m + fc_h * i / 3],
                    color='#888', linewidth=1, zorder=9)
        # Drawer handles
        for i in range(3):
            ax.add_patch(Circle((x + m + fc_w / 2, y + m + fc_h * (i + 0.5) / 3),
                                0.05, facecolor='#666', zorder=10))


def _draw_dimension_line(ax, x1, y1, x2, y2, label, orientation):
    """Draw dimension line"""
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
               arrowprops=dict(arrowstyle='<->', color='#333', lw=1.5))
    mid_x, mid_y = (x1 + x2) / 2, (y1 + y2) / 2
    if orientation == 'horizontal':
        ax.text(mid_x, mid_y - 0.2, label, ha='center', va='top',
               fontsize=9, color='#333', fontweight='bold',
               bbox=dict(boxstyle='round,pad=0.3', facecolor='white', edgecolor='none'))
    else:
        ax.text(mid_x - 0.2, mid_y, label, ha='right', va='center', rotation=90,
               fontsize=9, color='#333', fontweight='bold',
               bbox=dict(boxstyle='round,pad=0.3', facecolor='white', edgecolor='none'))


def _draw_title_block(ax, plot_width, plot_height, num_rooms):
    """Draw title block"""
    block_x, block_y, block_w, block_h = plot_width - 5, -1.8, 4.5, 1.2
    ax.add_patch(Rectangle((block_x, block_y), block_w, block_h,
                          facecolor='white', edgecolor='#1a1a1a', linewidth=2, zorder=15))
    ax.text(block_x + block_w/2, block_y + block_h - 0.25,
           'ARCHITECTURAL FLOOR PLAN',
           ha='center', va='center', fontsize=11, fontweight='bold',
           family='monospace', color='#1a1a1a', zorder=16)
    details = [f'Plot Size: {plot_width:.1f}m × {plot_height:.1f}m',
               f'Total Rooms: {num_rooms}', f'Scale: 1:100']
    y_offset = block_y + 0.5
    for detail in details:
        ax.text(block_x + 0.2, y_offset, detail,
               ha='left', va='center', fontsize=8,
               family='monospace', color='#333', zorder=16)
        y_offset -= 0.25


def _draw_north_arrow(ax, x, y):
    """Draw north arrow"""
    arrow_size = 0.6
    ax.annotate('', xy=(x, y + arrow_size), xytext=(x, y),
               arrowprops=dict(arrowstyle='->', color='black', lw=2.5))
    ax.text(x, y + arrow_size + 0.2, 'N',
           ha='center', va='bottom', fontsize=14, fontweight='bold',
           family='serif', color='black')
    ax.add_patch(Circle((x, y + arrow_size/2), arrow_size * 0.7,
                   fill=False, edgecolor='black', linewidth=1.5))


def _draw_scale_bar(ax, x, y, length):
    """Draw scale bar"""
    ax.plot([x, x + length], [y, y], linewidth=3, color='black')
    ax.plot([x, x], [y - 0.15, y + 0.15], linewidth=2, color='black')
    ax.plot([x + length, x + length], [y - 0.15, y + 0.15], linewidth=2, color='black')
    for i in range(1, 3):
        seg_x = x + (length / 3) * i
        ax.plot([seg_x, seg_x], [y - 0.1, y + 0.1], linewidth=1.5, color='black')
    ax.text(x + length/2, y - 0.35, f'SCALE: {length}m',
           ha='center', fontsize=9, fontweight='bold', color='black')


def _draw_grid_references(ax, plot_width, plot_height):
    """Draw grid references"""
    num_cols = min(5, int(plot_width / 5) + 1)
    for i in range(num_cols):
        x = (plot_width / num_cols) * (i + 0.5)
        label = chr(65 + i)
        ax.text(x, plot_height + 0.5, label,
               ha='center', va='center', fontsize=11, fontweight='bold',
               color='#333', bbox=dict(boxstyle='circle', facecolor='white', edgecolor='#333'))
    num_rows = min(5, int(plot_height / 5) + 1)
    for i in range(num_rows):
        y = (plot_height / num_rows) * (i + 0.5)
        label = str(i + 1)
        ax.text(-0.5, y, label,
               ha='center', va='center', fontsize=11, fontweight='bold',
               color='#333', bbox=dict(boxstyle='circle', facecolor='white', edgecolor='#333'))
