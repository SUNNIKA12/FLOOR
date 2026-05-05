# =============================================================================
# STUDENT 3 — Floor Plan Rendering
# Style: minimalist B&W architectural blueprint
# Features: correct door swings, feet+metres labels, kitchen triangle,
#           blueprint hatching, room schedule legend, scale bar
# =============================================================================

import math
import os
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Arc, Polygon
from matplotlib.lines import Line2D
from matplotlib import rcParams

from furniture import add_furniture

# ── Blueprint colour palette (B&W) ────────────────────────────────────────────
BG        = '#FFFFFF'       # white paper
WALL_FILL = '#1A1A1A'       # solid black walls
WALL_HATCH= '#555555'       # hatch lines on walls
ROOM_FILL = '#F8F8F8'       # very light grey room fill
CORR_FILL = '#EFEFEF'       # slightly darker for corridor
LINE_COL  = '#1A1A1A'       # all lines black
DIM_COL   = '#333333'       # dimension lines
WIN_COL   = '#2255AA'       # windows — only colour accent
DOOR_COL  = '#1A1A1A'       # doors black
TEXT_COL  = '#1A1A1A'       # all text black

M_TO_FT   = 3.28084         # 1 metre = 3.28084 feet


def save_layout_image(layouts_or_layout, plot_width, plot_height, style='bw', dpi=300, format='png'):
    """
    Render B&W blueprint floor plan and save as static/layout.png or .pdf.
    
    Args:
        layouts_or_layout: Either a single layout (list of rooms) or 
                          a list of layouts (for multi-floor)
        plot_width: Width in meters
        plot_height: Height in meters
        style: 'bw' for black & white blueprint, 'color' for colored rooms
        dpi: Resolution in dots per inch (default: 300, use 600 for PDF)
        format: Output format 'png' or 'pdf' (default: 'png')
    
    Returns:
        Path to the saved file
    """
    # Handle both single layout and multiple layouts
    if isinstance(layouts_or_layout, list) and len(layouts_or_layout) > 0:
        # Check if it's a list of layouts (multi-floor) or single layout (list of rooms)
        if isinstance(layouts_or_layout[0], list):
            # Multi-floor: list of layouts
            layouts = layouts_or_layout
        elif isinstance(layouts_or_layout[0], dict) and 'type' in layouts_or_layout[0]:
            # Single floor: list of rooms
            layouts = [layouts_or_layout]
        else:
            layouts = [layouts_or_layout]
    else:
        layouts = [layouts_or_layout]
    
    num_floors = len(layouts)
    static_dir = os.path.join(os.path.dirname(__file__), 'static')
    os.makedirs(static_dir, exist_ok=True)

    # Create figure based on number of floors
    if num_floors == 1:
        fig, axes = plt.subplots(1, 1, figsize=(22, 20))
        axes = [axes]
    elif num_floors == 2:
        fig, axes = plt.subplots(1, 2, figsize=(44, 20))
    else:  # 3 floors
        fig, axes = plt.subplots(1, 3, figsize=(66, 20))
    
    fig.patch.set_facecolor(BG)
    
    # Render each floor
    for floor_idx, (ax, layout) in enumerate(zip(axes, layouts)):
        floor_num = floor_idx + 1
        _render_single_floor(ax, layout, plot_width, plot_height, floor_num, num_floors, style)
    
    plt.tight_layout(pad=0.5)
    
    # Determine output filename based on format
    filename = f'layout.{format}'
    out = os.path.join(static_dir, filename)
    
    # Save with specified format and DPI
    plt.savefig(out, dpi=dpi, bbox_inches='tight',
                facecolor=BG, edgecolor='none', format=format)
    plt.close()
    print(f"Layout saved: {out} (format={format}, dpi={dpi})")
    
    return out


def _render_single_floor(ax, layout, plot_width, plot_height, floor_num, total_floors, style='bw'):
    """Render a single floor plan"""
    pad = 4.5
    ax.set_xlim(-pad, plot_width  + pad)
    ax.set_ylim(-pad, plot_height + pad)
    ax.set_aspect('equal', adjustable='box')
    ax.axis('off')
    
    # Floor label
    if total_floors > 1:
        floor_label = 'GROUND FLOOR' if floor_num == 1 else f'FLOOR {floor_num - 1}'
        ax.text(plot_width / 2, plot_height + pad - 0.8, floor_label,
                ha='center', va='top', fontsize=14, fontweight='bold',
                bbox=dict(boxstyle='round,pad=0.4', facecolor='#E8E8E8', 
                         edgecolor='#333', linewidth=2))

    # ── Exterior walls ─────────────────────────────────────────────────────
    _draw_exterior_walls(ax, plot_width, plot_height)

    # ── Entrance gate (ground floor only) ──────────────────────────────────
    if floor_num == 1:
        entry_room = next((r for r in layout if r['type'] == 'Entrance Hall'), None)
        _draw_entrance_gate(ax, plot_width, entry_room)

    # ── Rooms ──────────────────────────────────────────────────────────────
    for room in layout:
        _draw_room(ax, room, style)
        
        # Draw stairs if present
        if room.get('has_stairs'):
            _draw_stairs(ax, room)

    # ── Kitchen triangle annotation ────────────────────────────────────────
    _draw_kitchen_triangle(ax, layout)

    # ── Overall dimension lines (metres + feet) ────────────────────────────
    w_ft = plot_width  * M_TO_FT
    h_ft = plot_height * M_TO_FT
    _dim_line(ax, 0, -1.5, plot_width, -1.5,
              f'{plot_width:.1f} m  ({w_ft:.0f} ft)', 'h')
    _dim_line(ax, -1.5, 0, -1.5, plot_height,
              f'{plot_height:.1f} m  ({h_ft:.0f} ft)', 'v')

    # ── Annotations ────────────────────────────────────────────────────────
    num_rooms = len([r for r in layout
                     if r['type'] not in ('Corridor', 'Entrance Hall')])
    _draw_title_block(ax, plot_width, plot_height, num_rooms, floor_num, total_floors)
    _draw_north_arrow(ax, plot_width + 2.5, plot_height - 1.2)
    _draw_scale_bar(ax, 0.5, -2.8, 5)
    _draw_grid_refs(ax, plot_width, plot_height)
    _draw_legend(ax, layout, plot_width, plot_height)

    # ── Drawing border ─────────────────────────────────────────────────────
    for lw, off in [(5, 0.05), (1.5, 0.35)]:
        b0x, b0y = -pad + off, -pad + off
        b1x, b1y = plot_width + pad - off, plot_height + pad - off
        ax.add_patch(Rectangle((b0x, b0y), b1x - b0x, b1y - b0y,
                                linewidth=lw, edgecolor=LINE_COL,
                                facecolor='none', zorder=20))


def _draw_stairs(ax, room):
    """Draw staircase symbol"""
    if not room.get('has_stairs'):
        return
    
    stairs = room['stairs_position']
    sx, sy = stairs['x'], stairs['y']
    sw, sh = stairs['width'], stairs['height']
    
    # Draw stair outline
    ax.add_patch(Rectangle((sx, sy), sw, sh,
                           facecolor='#F0F0F0',
                           edgecolor=LINE_COL,
                           linewidth=2, zorder=10))
    
    # Draw stair treads
    num_steps = 10
    step_h = sh / num_steps
    for i in range(num_steps):
        y_step = sy + i * step_h
        ax.plot([sx, sx + sw], [y_step, y_step],
                color=LINE_COL, linewidth=0.8, zorder=11)
    
    # Arrow indicating direction
    arrow_y = sy + sh / 2
    ax.annotate('', xy=(sx + sw - 0.15, arrow_y),
                xytext=(sx + 0.15, arrow_y),
                arrowprops=dict(arrowstyle='->', lw=2, color=LINE_COL),
                zorder=12)
    
    # Label
    ax.text(sx + sw/2, sy + sh + 0.15, 'UP',
            ha='center', va='bottom',
            fontsize=7, fontweight='bold',
            color=LINE_COL, zorder=12)


def _old_save_layout_image(layout, plot_width, plot_height):
    """Original single-floor rendering (kept for reference)"""
    static_dir = os.path.join(os.path.dirname(__file__), 'static')
    os.makedirs(static_dir, exist_ok=True)

    fig, ax = plt.subplots(figsize=(22, 20))
    fig.patch.set_facecolor(BG)

    pad = 4.5
    ax.set_xlim(-pad, plot_width  + pad)
    ax.set_ylim(-pad, plot_height + pad)
    ax.set_aspect('equal', adjustable='box')
    ax.axis('off')

    # ── Exterior walls ─────────────────────────────────────────────────────
    _draw_exterior_walls(ax, plot_width, plot_height)

    # ── Entrance gate ──────────────────────────────────────────────────────
    entry_room = next((r for r in layout if r['type'] == 'Entrance Hall'), None)
    _draw_entrance_gate(ax, plot_width, entry_room)

    # ── Rooms ──────────────────────────────────────────────────────────────
    for room in layout:
        _draw_room(ax, room)

    # ── Kitchen triangle annotation ────────────────────────────────────────
    _draw_kitchen_triangle(ax, layout)

    # ── Overall dimension lines (metres + feet) ────────────────────────────
    w_ft = plot_width  * M_TO_FT
    h_ft = plot_height * M_TO_FT
    _dim_line(ax, 0, -1.5, plot_width, -1.5,
              f'{plot_width:.1f} m  ({w_ft:.0f} ft)', 'h')
    _dim_line(ax, -1.5, 0, -1.5, plot_height,
              f'{plot_height:.1f} m  ({h_ft:.0f} ft)', 'v')

    # ── Annotations ────────────────────────────────────────────────────────
    num_rooms = len([r for r in layout
                     if r['type'] not in ('Corridor', 'Entrance Hall')])
    _draw_title_block(ax, plot_width, plot_height, num_rooms)
    _draw_north_arrow(ax, plot_width + 2.5, plot_height - 1.2)
    _draw_scale_bar(ax, 0.5, -2.8, 5)
    _draw_grid_refs(ax, plot_width, plot_height)
    _draw_legend(ax, layout, plot_width, plot_height)

    # ── Drawing border ─────────────────────────────────────────────────────
    for lw, off in [(5, 0.05), (1.5, 0.35)]:
        b0x, b0y = -pad + off, -pad + off
        b1x, b1y = plot_width + pad - off, plot_height + pad - off
        ax.add_patch(Rectangle((b0x, b0y), b1x - b0x, b1y - b0y,
                                linewidth=lw, edgecolor=LINE_COL,
                                facecolor='none', zorder=20))

    plt.tight_layout(pad=0.2)
    out = os.path.join(static_dir, 'layout.png')
    plt.savefig(out, dpi=300, bbox_inches='tight',
                facecolor=BG, edgecolor='none')
    plt.close()
    print(f"Layout saved: {out}")


# ── Exterior walls ─────────────────────────────────────────────────────────────

def _draw_exterior_walls(ax, pw, ph):
    WT = 0.30
    # Solid black exterior wall band
    ax.add_patch(Rectangle((0, 0), pw, ph,
                            linewidth=0, facecolor=WALL_FILL, zorder=1))
    # White interior
    ax.add_patch(Rectangle((WT, WT), pw - 2*WT, ph - 2*WT,
                            linewidth=0, facecolor=BG, zorder=2))
    # Diagonal hatch on wall band (standard masonry symbol)
    gap = 0.15
    for lx in np.arange(0, pw + ph, gap):
        x0, y0 = max(0, lx - ph), min(ph, lx)
        x1, y1 = min(pw, lx),     max(0, lx - pw)
        ax.plot([x0, x1], [y0, y1], color='#888', linewidth=0.3,
                alpha=0.4, zorder=1)


# ── Entrance gate ──────────────────────────────────────────────────────────────

def _draw_entrance_gate(ax, plot_width, entry_room):
    WT = 0.30
    if entry_room:
        er_x, er_w = entry_room['x'], entry_room['width']
        gate_w = min(er_w * 0.60, 2.2)
        gate_x = er_x + er_w / 2 - gate_w / 2
    else:
        gate_w = min(2.2, plot_width * 0.18)
        gate_x = plot_width / 2 - gate_w / 2

    # Clear wall gap
    ax.add_patch(Rectangle((gate_x, -0.05), gate_w, WT + 0.1,
                            linewidth=0, facecolor=BG, zorder=3))

    # Pillars (solid black squares)
    pw2 = 0.30
    for px in [gate_x - pw2, gate_x + gate_w]:
        ax.add_patch(Rectangle((px, -0.30), pw2, 0.60,
                                linewidth=1.5, edgecolor=LINE_COL,
                                facecolor='#555', zorder=6))

    # Gate leaves (open 60°) — black lines
    leaf_w = gate_w / 2 - 0.05
    for side, sign in [('left', 1), ('right', -1)]:
        hx = gate_x if side == 'left' else gate_x + gate_w
        ar = math.radians(60 * sign)
        ex = hx + leaf_w * math.cos(ar)
        ey = WT / 2 + leaf_w * math.sin(abs(ar))
        ax.plot([hx, ex], [WT / 2, ey],
                linewidth=3.5, color=LINE_COL, solid_capstyle='round', zorder=6)
        t1, t2 = (0, 60) if side == 'left' else (120, 180)
        ax.add_patch(Arc((hx, WT / 2), leaf_w * 2, leaf_w * 2,
                         angle=0, theta1=t1, theta2=t2,
                         linewidth=0.8, color='#555', linestyle='--', zorder=5))

    # Label
    ax.text(gate_x + gate_w / 2, -0.55, '▲  ENTRANCE',
            ha='center', va='top', fontsize=8, fontweight='bold',
            color=TEXT_COL, family='monospace', zorder=8)

    # Driveway (thin hatched strip)
    path_w = gate_w + 1.0
    path_x = gate_x + gate_w / 2 - path_w / 2
    ax.add_patch(Rectangle((path_x, -0.55), path_w, 0.55,
                            linewidth=1, edgecolor='#888',
                            facecolor='#E8E8E8', zorder=1))
    for sx in [path_x, path_x + path_w]:
        ax.plot([sx, sx], [-0.55, 0],
                linewidth=1, color='#888', linestyle=':', zorder=2)


# ── Room rendering ─────────────────────────────────────────────────────────────

def _draw_room(ax, room, style='bw'):
    rx, ry, rw, rh = room['x'], room['y'], room['width'], room['height']
    IW = 0.12
    is_corr = room['type'] == 'Corridor'

    # Room fill - use color if style='color', otherwise B&W
    if style == 'color':
        # Use the room's color from the catalogue
        fill = room.get('color', '#F8F8F8')
        # Slightly lighter for corridors
        if is_corr:
            fill = '#F5F5F5'
    else:
        # Original B&W style
        fill = '#EFEFEF' if is_corr else '#F8F8F8'
    
    ax.add_patch(Rectangle((rx, ry), rw, rh,
                            linewidth=0, facecolor=fill, zorder=3))

    # Interior wall partitions
    for wx, wy, ww, wh in [
        (rx,        ry - IW,    rw,    IW * 2),
        (rx,        ry+rh - IW, rw,    IW * 2),
        (rx - IW,   ry,         IW*2,  rh),
        (rx+rw-IW,  ry,         IW*2,  rh),
    ]:
        ax.add_patch(Rectangle((wx, wy), ww, wh,
                                linewidth=0, facecolor=WALL_FILL, zorder=4))

    if is_corr:
        cx, cy = rx + rw / 2, ry + rh / 2
        ax.text(cx, cy, 'CORRIDOR',
                ha='center', va='center', fontsize=7,
                color='#888', family='monospace', style='italic', zorder=11)
        # Doors on corridor
        for door in room.get('doors', []):
            _draw_door(ax, door)
        return

    # Subtle floor grid texture
    gap = max(0.8, min(rw, rh) * 0.30)
    for lx in np.arange(rx + gap, rx + rw, gap):
        ax.plot([lx, lx], [ry, ry + rh],
                color='#00000008', linewidth=0.5, zorder=3)
    for ly in np.arange(ry + gap, ry + rh, gap):
        ax.plot([rx, rx + rw], [ly, ly],
                color='#00000008', linewidth=0.5, zorder=3)

    # Room label — name + metres + feet, centred
    cx, cy = rx + rw / 2, ry + rh / 2
    fs = min(10, max(7, int(min(rw, rh) * 0.55)))
    w_ft = rw * M_TO_FT
    h_ft = rh * M_TO_FT

    ax.text(cx, cy + rh * 0.10, room['type'].upper(),
            ha='center', va='center', fontsize=fs,
            fontweight='bold', color=TEXT_COL, family='monospace', zorder=11,
            bbox=dict(boxstyle='round,pad=0.18',
                      facecolor='white', edgecolor='none', alpha=0.80))
    ax.text(cx, cy - rh * 0.04,
            f"{rw:.1f} × {rh:.1f} m",
            ha='center', va='center', fontsize=max(6, fs - 2),
            color='#444', family='monospace', zorder=11)
    ax.text(cx, cy - rh * 0.16,
            f"({w_ft:.0f}′ × {h_ft:.0f}′)",
            ha='center', va='center', fontsize=max(6, fs - 2),
            color='#666', family='monospace', zorder=11)

    # Room dimension lines (inside room, offset 0.3m from walls)
    dim_offset = 0.3
    # Horizontal dimension (width) - bottom of room
    _dim_line(ax, rx + dim_offset, ry + dim_offset, 
              rx + rw - dim_offset, ry + dim_offset,
              f'{rw:.1f} m  ({w_ft:.0f} ft)', 'h')
    # Vertical dimension (height) - left side of room
    _dim_line(ax, rx + dim_offset, ry + dim_offset,
              rx + dim_offset, ry + rh - dim_offset,
              f'{rh:.1f} m  ({h_ft:.0f} ft)', 'v')

    # Doors and windows
    for door in room.get('doors', []):
        _draw_door(ax, door)
    for window in room.get('windows', []):
        _draw_window(ax, window)

    # Furniture
    add_furniture(ax, room)


# ── Door symbol ────────────────────────────────────────────────────────────────

def _draw_door(ax, door):
    """
    Architectural door: white gap + solid panel + dashed swing arc.
    Swing direction is always INWARD (into the room).
    bottom wall → arc opens upward (into room above)
    top wall    → arc opens downward (into room below)
    left wall   → arc opens rightward (into room)
    right wall  → arc opens leftward (into room)
    """
    dx, dy, dw = door['x'], door['y'], door['width']
    wall = door.get('wall', 'bottom')

    if wall in ('bottom', 'top'):
        ax.add_patch(Rectangle((dx, dy - 0.08), dw, 0.16,
                                linewidth=0, facecolor=BG, zorder=5))
        ax.add_line(Line2D([dx, dx + dw], [dy, dy],
                           linewidth=2.5, color=DOOR_COL, zorder=6))
        # Inward swing: bottom wall → arc goes UP (theta 0→90)
        #               top wall   → arc goes DOWN (theta 180→270)
        t1, t2 = (0, 90) if wall == 'bottom' else (180, 270)
        ax.add_patch(Arc((dx, dy), dw * 2, dw * 2,
                         angle=0, theta1=t1, theta2=t2,
                         linewidth=1.0, color='#444', linestyle='--', zorder=6))
        ax.add_patch(Circle((dx + dw * 0.88, dy), 0.06,
                             facecolor='#555', edgecolor='none', zorder=7))
    else:
        ax.add_patch(Rectangle((dx - 0.08, dy), 0.16, dw,
                                linewidth=0, facecolor=BG, zorder=5))
        ax.add_line(Line2D([dx, dx], [dy, dy + dw],
                           linewidth=2.5, color=DOOR_COL, zorder=6))
        # right wall → arc goes LEFT (90→180), left wall → arc goes RIGHT (270→360)
        t1, t2 = (90, 180) if wall == 'right' else (270, 360)
        ax.add_patch(Arc((dx, dy), dw * 2, dw * 2,
                         angle=0, theta1=t1, theta2=t2,
                         linewidth=1.0, color='#444', linestyle='--', zorder=6))
        ax.add_patch(Circle((dx, dy + dw * 0.88), 0.06,
                             facecolor='#555', edgecolor='none', zorder=7))


# ── Window symbol ──────────────────────────────────────────────────────────────

def _draw_window(ax, window):
    """Double parallel lines with centre pane divider — blue accent on B&W plan."""
    ori = window['orientation']
    GAP = 0.10

    if ori in ('top', 'bottom'):
        wx, wy, ww = window['x'], window['y'], window['width']
        sign = -1 if ori == 'top' else 1
        for off in [0, sign * GAP]:
            ax.plot([wx, wx + ww], [wy + off, wy + off],
                    linewidth=3.5, color=WIN_COL, zorder=7, solid_capstyle='butt')
        ax.plot([wx + ww / 2, wx + ww / 2], [wy, wy + sign * GAP],
                linewidth=1, color=WIN_COL, zorder=7)
    elif ori in ('left', 'right'):
        wx, wy, wh = window['x'], window['y'], window['height']
        sign = 1 if ori == 'right' else -1
        for off in [0, sign * GAP]:
            ax.plot([wx + off, wx + off], [wy, wy + wh],
                    linewidth=3.5, color=WIN_COL, zorder=7, solid_capstyle='butt')
        ax.plot([wx, wx + sign * GAP], [wy + wh / 2, wy + wh / 2],
                linewidth=1, color=WIN_COL, zorder=7)


# ── Kitchen triangle ───────────────────────────────────────────────────────────

def _draw_kitchen_triangle(ax, layout):
    """
    Draw the kitchen work triangle (stove–sink–fridge) as a dashed red triangle.
    Uses actual room coordinates to compute fixture positions.
    """
    kitchen = next((r for r in layout if r['type'] == 'Kitchen'), None)
    if not kitchen:
        return

    kx, ky, kw, kh = kitchen['x'], kitchen['y'], kitchen['width'], kitchen['height']
    m  = 0.22
    cd = min(0.58, min(kw, kh) * 0.18)   # counter depth — matches furniture.py

    # Positions matching _kitchen() in furniture.py exactly
    stove_x  = kx + m + 0.12 + min(0.80, (kw - 2*m) * 0.32) / 2
    stove_y  = ky + m + cd / 2

    sink_x   = kx + m + (kw - 2*m) * 0.55
    sink_y   = ky + m + cd / 2

    fridge_x = kx + m + cd + 0.06 + min(0.62, kw * 0.17) / 2
    fridge_y = ky + kh - min(0.68, kh * 0.17) / 2 - m

    # Only draw if all three points are inside the kitchen
    def inside(px, py):
        return kx + 0.1 < px < kx + kw - 0.1 and ky + 0.1 < py < ky + kh - 0.1

    if not (inside(stove_x, stove_y) and inside(sink_x, sink_y) and
            inside(fridge_x, fridge_y)):
        return

    xs = [stove_x, sink_x, fridge_x, stove_x]
    ys = [stove_y, sink_y, fridge_y, stove_y]
    ax.plot(xs, ys, linewidth=1.0, color='#CC0000',
            linestyle='--', zorder=9, alpha=0.75)

    for label, (px, py) in [('S', (stove_x, stove_y)),
                              ('K', (sink_x,  sink_y)),
                              ('F', (fridge_x, fridge_y))]:
        ax.text(px, py + 0.20, label, ha='center', va='bottom',
                fontsize=6, color='#CC0000', fontweight='bold', zorder=10)


# ── Dimension line ─────────────────────────────────────────────────────────────

def _dim_line(ax, x1, y1, x2, y2, label, orientation):
    ax.annotate('', xy=(x2, y2), xytext=(x1, y1),
                arrowprops=dict(arrowstyle='<->', color=DIM_COL, lw=1.5))
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    if orientation == 'h':
        ax.text(mx, my - 0.25, label, ha='center', va='top',
                fontsize=8, color=DIM_COL, fontweight='bold',
                family='monospace',
                bbox=dict(boxstyle='round,pad=0.2',
                          facecolor='white', edgecolor='none'))
    else:
        ax.text(mx - 0.25, my, label, ha='right', va='center', rotation=90,
                fontsize=8, color=DIM_COL, fontweight='bold',
                family='monospace',
                bbox=dict(boxstyle='round,pad=0.2',
                          facecolor='white', edgecolor='none'))


# ── Title block ────────────────────────────────────────────────────────────────

def _draw_title_block(ax, plot_width, plot_height, num_rooms, floor_num=1, total_floors=1):
    bw = min(plot_width, 9.0)
    bh = 1.8
    bx = plot_width / 2 - bw / 2
    by = -3.2

    # Outer border
    ax.add_patch(Rectangle((bx, by), bw, bh,
                            facecolor=BG, edgecolor=LINE_COL,
                            linewidth=2, zorder=15))
    # Header band
    ax.add_patch(Rectangle((bx, by + bh - 0.55), bw, 0.55,
                            facecolor=LINE_COL, edgecolor='none',
                            linewidth=0, zorder=15))
    ax.text(bx + bw / 2, by + bh - 0.27, 'ARCHITECTURAL FLOOR PLAN',
            ha='center', va='center', fontsize=min(11, bw * 1.2),
            fontweight='bold', family='monospace', color='white', zorder=16)

    # Vertical divider
    ax.plot([bx + bw / 2, bx + bw / 2], [by, by + bh - 0.55],
            color='#888', linewidth=0.8, zorder=16)

    col1 = [f'Plot : {plot_width:.0f} m × {plot_height:.0f} m',
            f'       ({plot_width*M_TO_FT:.0f} ft × {plot_height*M_TO_FT:.0f} ft)',
            f'Rooms: {num_rooms}']
    col2 = ['Scale : 1:100',
            'Style : Blueprint',
            'AI Floor Plan Generator']

    yo = by + bh - 0.80
    for txt in col1:
        ax.text(bx + 0.25, yo, txt, ha='left', va='center',
                fontsize=7.5, family='monospace', color=TEXT_COL, zorder=16)
        yo -= 0.30
    yo = by + bh - 0.80
    for txt in col2:
        ax.text(bx + bw / 2 + 0.20, yo, txt, ha='left', va='center',
                fontsize=7.5, family='monospace', color=TEXT_COL, zorder=16)
        yo -= 0.30


# ── Scale bar ──────────────────────────────────────────────────────────────────

def _draw_scale_bar(ax, x, y, length):
    """Alternating B&W segmented scale bar."""
    seg = length / 5
    for i in range(5):
        fc = LINE_COL if i % 2 == 0 else BG
        ax.add_patch(Rectangle((x + i * seg, y - 0.14), seg, 0.28,
                                facecolor=fc, edgecolor=LINE_COL,
                                linewidth=1.2, zorder=12))
    ax.text(x,          y - 0.42, '0',          ha='center', fontsize=7.5,
            color=TEXT_COL, family='monospace')
    ax.text(x + length/2, y - 0.42, f'{length//2}m', ha='center', fontsize=7.5,
            color=TEXT_COL, family='monospace')
    ax.text(x + length, y - 0.42, f'{length}m', ha='center', fontsize=7.5,
            color=TEXT_COL, family='monospace')
    ax.text(x + length/2, y + 0.42, 'SCALE  1 : 100',
            ha='center', fontsize=8, fontweight='bold',
            family='monospace', color=TEXT_COL)


# ── North arrow ────────────────────────────────────────────────────────────────

def _draw_north_arrow(ax, x, y):
    r = 0.55
    ax.add_patch(Circle((x, y), r, fill=False,
                         edgecolor=LINE_COL, linewidth=1.8, zorder=12))
    theta = np.linspace(0, np.pi, 50)
    ax.fill(x + r * np.sin(theta), y + r * np.cos(theta),
            color=LINE_COL, zorder=12)
    ax.plot([x, x], [y - r, y + r], color=LINE_COL, linewidth=1.5, zorder=13)
    ax.text(x, y + r + 0.25, 'N',
            ha='center', va='bottom', fontsize=13,
            fontweight='bold', family='serif', color=LINE_COL, zorder=13)


# ── Grid references ────────────────────────────────────────────────────────────

def _draw_grid_refs(ax, plot_width, plot_height):
    num_cols = min(6, int(plot_width / 5) + 1)
    for i in range(num_cols):
        gx = (plot_width / num_cols) * (i + 0.5)
        ax.text(gx, plot_height + 0.60, chr(65 + i),
                ha='center', va='center', fontsize=9, fontweight='bold',
                color=TEXT_COL, family='monospace',
                bbox=dict(boxstyle='circle,pad=0.3',
                          facecolor=BG, edgecolor=LINE_COL, linewidth=1.2))

    num_rows = min(6, int(plot_height / 5) + 1)
    for i in range(num_rows):
        gy = (plot_height / num_rows) * (i + 0.5)
        ax.text(-0.60, gy, str(i + 1),
                ha='center', va='center', fontsize=9, fontweight='bold',
                color=TEXT_COL, family='monospace',
                bbox=dict(boxstyle='circle,pad=0.3',
                          facecolor=BG, edgecolor=LINE_COL, linewidth=1.2))


# ── Room schedule legend ───────────────────────────────────────────────────────

def _draw_legend(ax, layout, plot_width, plot_height):
    skip  = {'Corridor'}
    rooms = [r for r in layout if r['type'] not in skip]
    if not rooms:
        return

    lx      = plot_width + 0.5
    ly_top  = plot_height
    row_h   = 0.52
    box_w   = 3.8
    box_h   = len(rooms) * row_h + 0.85

    ax.add_patch(Rectangle((lx - 0.1, ly_top - box_h), box_w, box_h,
                            facecolor=BG, edgecolor=LINE_COL,
                            linewidth=1.5, zorder=12))

    # Header
    ax.add_patch(Rectangle((lx - 0.1, ly_top - 0.50), box_w, 0.50,
                            facecolor=LINE_COL, edgecolor='none',
                            linewidth=0, zorder=12))
    ax.text(lx + box_w / 2 - 0.1, ly_top - 0.25, 'ROOM SCHEDULE',
            ha='center', va='center', fontsize=8.5, fontweight='bold',
            family='monospace', color='white', zorder=13)

    # Column headers
    ax.text(lx + 0.55, ly_top - 0.62, 'ROOM',
            ha='left', va='center', fontsize=7, color='#555',
            family='monospace', zorder=13)
    ax.text(lx + box_w - 0.15, ly_top - 0.62, 'AREA',
            ha='right', va='center', fontsize=7, color='#555',
            family='monospace', zorder=13)
    ax.plot([lx - 0.1, lx + box_w - 0.1],
            [ly_top - 0.72, ly_top - 0.72],
            color='#888', linewidth=0.8, zorder=13)

    for i, room in enumerate(rooms):
        ry2 = ly_top - 0.85 - i * row_h
        # Hatch swatch (B&W)
        ax.add_patch(Rectangle((lx, ry2 - 0.16), 0.30, 0.30,
                                facecolor=ROOM_FILL, edgecolor=LINE_COL,
                                linewidth=1, zorder=13))
        ax.text(lx + 0.42, ry2, room['type'],
                ha='left', va='center', fontsize=7.5,
                color=TEXT_COL, family='monospace', zorder=13)
        area_ft = room['area'] * (M_TO_FT ** 2)
        ax.text(lx + box_w - 0.15, ry2,
                f"{room['area']:.0f} m²\n({area_ft:.0f} ft²)",
                ha='right', va='center', fontsize=6.5,
                color='#444', family='monospace', zorder=13)
