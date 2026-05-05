# =============================================================================
# STUDENT 4 — Furniture Placement  (B&W Blueprint Style)
# Furniture fills the full room — distributed top-to-bottom
# =============================================================================

import math
import matplotlib.patches as patches
from matplotlib.patches import Rectangle, Circle, Arc

# B&W palette
_F_DARK  = '#555555'
_F_MID   = '#888888'
_F_LIGHT = '#CCCCCC'
_F_WHITE = '#F0F0F0'
_F_EDGE  = '#222222'


def add_furniture(ax, room):
    if room['type'] == 'Corridor':
        return
    if room['width'] < 2.0 or room['height'] < 2.0:
        return
    dispatch = {
        'Living Room':    _living_room,
        'Master Bedroom': _bedroom,
        'Bedroom':        _bedroom,
        'Kitchen':        _kitchen,
        'Bathroom':       _bathroom,
        'Master Bathroom': _bathroom,
        'Dining Room':    _dining_room,
        'Study':          _study,
        'Entrance Hall':  _entrance_hall,
        'Storage':        _storage,
        'Balcony':        _balcony,
    }
    fn = dispatch.get(room['type'])
    if fn:
        fn(ax, room)


def _s(v, dim, frac=0.45, mn=0.25):
    return max(mn, min(v, dim * frac))


def _fits(ix, iy, iw, ih, rx, ry, rw, rh, mg=0.22):
    return (ix >= rx+mg and iy >= ry+mg and
            ix+iw <= rx+rw-mg and iy+ih <= ry+rh-mg)


def _blocks_door(ix, iy, iw, ih, room, clearance=1.2):
    """Check if furniture item blocks any door in the room"""
    if 'doors' not in room:
        return False
    
    for door in room['doors']:
        dx, dy, dw = door['x'], door['y'], door.get('width', 0.9)
        wall = door.get('wall', 'bottom')
        
        # Define door clearance zone based on wall position
        if wall == 'bottom':
            # Door on bottom wall - keep area in front clear (upward)
            door_zone = (dx - clearance/2, dy, dw + clearance, clearance)
        elif wall == 'top':
            # Door on top wall - keep area in front clear (downward)
            door_zone = (dx - clearance/2, dy - clearance, dw + clearance, clearance)
        elif wall == 'left':
            # Door on left wall - keep area in front clear (rightward)
            door_zone = (dx, dy - clearance/2, clearance, dw + clearance)
        elif wall == 'right':
            # Door on right wall - keep area in front clear (leftward)
            door_zone = (dx - clearance, dy - clearance/2, clearance, dw + clearance)
        else:
            continue
        
        # Check if furniture overlaps with door clearance zone
        dz_x, dz_y, dz_w, dz_h = door_zone
        if not (ix + iw < dz_x or ix > dz_x + dz_w or
                iy + ih < dz_y or iy > dz_y + dz_h):
            return True
    
    return False


def _living_room(ax, room):
    x, y, w, h = room['x'], room['y'], room['width'], room['height']
    m = 0.30

    # TV unit — against top wall
    tw = _s(min(w-2*m, 2.2), w, 0.70)
    th = _s(0.40, h, 0.08)
    tx = x + w/2 - tw/2
    ty = y + h - th - m
    if _fits(tx, ty, tw, th, x, y, w, h) and not _blocks_door(tx, ty, tw, th, room):
        ax.add_patch(Rectangle((tx, ty), tw, th, facecolor=_F_DARK, edgecolor=_F_EDGE, linewidth=1.5, zorder=8))
        ax.add_patch(Rectangle((tx+0.07, ty+0.04), tw-0.14, th-0.10, facecolor='#111', edgecolor=_F_EDGE, linewidth=1, zorder=9))

    # Sofa — middle of room, facing TV
    sw = _s(min(w-2*m, 2.4), w, 0.65)
    sh = _s(0.90, h, 0.15)
    sx = x + w/2 - sw/2
    sy = y + h * 0.38
    if _fits(sx, sy, sw, sh, x, y, w, h) and not _blocks_door(sx, sy, sw, sh, room):
        ax.add_patch(Rectangle((sx, sy), sw, sh, facecolor=_F_MID, edgecolor=_F_EDGE, linewidth=1.5, zorder=8))
        ax.plot([sx, sx+sw], [sy+sh-0.20, sy+sh-0.20], color=_F_EDGE, linewidth=1, zorder=9)
        for ax_ in [sx, sx+sw-0.20]:
            ax.add_patch(Rectangle((ax_, sy), 0.20, sh, facecolor=_F_DARK, edgecolor=_F_EDGE, linewidth=1, zorder=9))

    # Coffee table — between sofa and TV
    cw = _s(min(w*0.35, 1.2), w, 0.35)
    ch = _s(0.60, h, 0.10)
    cx2 = x + w/2 - cw/2
    cy2 = sy + sh + 0.25
    if _fits(cx2, cy2, cw, ch, x, y, w, h) and not _blocks_door(cx2, cy2, cw, ch, room):
        ax.add_patch(Rectangle((cx2, cy2), cw, ch, facecolor=_F_LIGHT, edgecolor=_F_EDGE, linewidth=1.5, zorder=8))

    # Armchair — bottom corner
    if w > 4.0:
        ac = _s(0.85, w, 0.18)
        acx = x + w - ac - m
        acy = y + m
        if _fits(acx, acy, ac, ac, x, y, w, h) and not _blocks_door(acx, acy, ac, ac, room):
            ax.add_patch(Rectangle((acx, acy), ac, ac, facecolor=_F_MID, edgecolor=_F_EDGE, linewidth=1.5, zorder=8))
            ax.plot([acx, acx+ac], [acy+ac-0.18, acy+ac-0.18], color=_F_EDGE, linewidth=1, zorder=9)

    # Side table — bottom-left
    if not _blocks_door(x+m, y+m, 0.5, 0.5, room):
        ax.add_patch(Circle((x+m+0.25, y+m+0.25), 0.22, facecolor=_F_LIGHT, edgecolor=_F_EDGE, linewidth=1.5, zorder=8))


def _bedroom(ax, room):
    x, y, w, h = room['x'], room['y'], room['width'], room['height']
    m = 0.30

    # Bed — upper portion of room
    bw = _s(min(w-2*m, 1.8), w, 0.60)
    bh = _s(min(h*0.45, 2.1), h, 0.45)
    bx = x + w/2 - bw/2
    by = y + h - bh - m

    if not _fits(bx, by, bw, bh, x, y, w, h) or _blocks_door(bx, by, bw, bh, room):
        return

    ax.add_patch(Rectangle((bx, by), bw, bh, facecolor=_F_LIGHT, edgecolor=_F_EDGE, linewidth=2, zorder=8))
    ax.add_patch(Rectangle((bx+0.08, by+0.08), bw-0.16, bh-0.28, facecolor=_F_WHITE, edgecolor=_F_LIGHT, linewidth=1, zorder=9))
    ax.add_patch(Rectangle((bx, by+bh-0.32), bw, 0.32, facecolor=_F_DARK, edgecolor=_F_EDGE, linewidth=2, zorder=9))
    pw = (bw - 0.30) / 2
    for i in range(2):
        ax.add_patch(Rectangle((bx+0.08+i*(pw+0.08), by+bh-0.56), pw, 0.22, facecolor=_F_WHITE, edgecolor=_F_LIGHT, linewidth=1, zorder=10))

    # Nightstands
    ns = _s(0.45, w, 0.12)
    for nsx in [bx - ns - 0.12, bx + bw + 0.12]:
        nsy = by + bh - ns - 0.10
        if _fits(nsx, nsy, ns, ns, x, y, w, h) and not _blocks_door(nsx, nsy, ns, ns, room):
            ax.add_patch(Rectangle((nsx, nsy), ns, ns, facecolor=_F_MID, edgecolor=_F_EDGE, linewidth=1.5, zorder=8))

    # Wardrobe — against bottom wall
    wdw = _s(min(w-2*m, 2.0), w, 0.65)
    wdh = _s(0.55, h, 0.12)
    wdx = x + w/2 - wdw/2
    wdy = y + m
    if _fits(wdx, wdy, wdw, wdh, x, y, w, h) and not _blocks_door(wdx, wdy, wdw, wdh, room):
        ax.add_patch(Rectangle((wdx, wdy), wdw, wdh, facecolor=_F_LIGHT, edgecolor=_F_EDGE, linewidth=2, zorder=8))
        dw = wdw / 3
        for i in range(3):
            ax.plot([wdx+dw*i, wdx+dw*i], [wdy, wdy+wdh], color=_F_EDGE, linewidth=1, zorder=9)
            ax.add_patch(Circle((wdx+dw*i+dw*0.75, wdy+wdh/2), 0.05, facecolor=_F_MID, zorder=10))


def _kitchen(ax, room):
    x, y, w, h = room['x'], room['y'], room['width'], room['height']
    m = 0.25
    cd = _s(0.60, min(w, h), 0.18)
    bw = w - 2*m

    # Bottom counter
    if not _blocks_door(x+m, y+m, bw, cd, room):
        ax.add_patch(Rectangle((x+m, y+m), bw, cd, facecolor=_F_LIGHT, edgecolor=_F_EDGE, linewidth=2, zorder=8))
        ax.plot([x+m, x+m+bw], [y+m+cd]*2, color=_F_EDGE, linewidth=1, zorder=9)

        # Stove — left side
        stw = min(0.85, bw * 0.35)
        stx = x + m + 0.15
        ax.add_patch(Rectangle((stx, y+m+0.04), stw, cd-0.08, facecolor=_F_MID, edgecolor=_F_EDGE, linewidth=1.5, zorder=9))
        for bx2, by2 in [(stx+0.18, y+m+0.14), (stx+0.18, y+m+0.36),
                         (stx+stw-0.18, y+m+0.14), (stx+stw-0.18, y+m+0.36)]:
            if bx2 < x + m + bw - 0.1:
                ax.add_patch(Circle((bx2, by2), 0.09, facecolor=_F_DARK, edgecolor=_F_EDGE, linewidth=1, zorder=10))

        # Sink — right side
        sk_cx = x + m + bw * 0.72
        for off in [-0.20, 0.20]:
            ax.add_patch(Rectangle((sk_cx+off-0.15, y+m+0.08), 0.30, 0.26, facecolor=_F_WHITE, edgecolor=_F_MID, linewidth=1.5, zorder=9))
        ax.plot([sk_cx]*2, [y+m+0.08, y+m+0.28], color=_F_MID, linewidth=2, zorder=10)

    # Left wall counter (L-shape)
    lh = _s(min(h-2*m-cd, 2.0), h, 0.40)
    if lh > 0.5 and not _blocks_door(x+m, y+m+cd, cd, lh, room):
        ax.add_patch(Rectangle((x+m, y+m+cd), cd, lh, facecolor=_F_LIGHT, edgecolor=_F_EDGE, linewidth=2, zorder=8))

    # Fridge — top-left
    fw = _s(0.65, w, 0.18); fh = _s(0.72, h, 0.18)
    fx = x + m + cd + 0.08; fy = y + h - fh - m
    if _fits(fx, fy, fw, fh, x, y, w, h) and not _blocks_door(fx, fy, fw, fh, room):
        ax.add_patch(Rectangle((fx, fy), fw, fh, facecolor=_F_WHITE, edgecolor=_F_MID, linewidth=2, zorder=8))
        ax.plot([fx+fw/2]*2, [fy, fy+fh], color=_F_MID, linewidth=1, zorder=9)
        ax.plot([fx+0.12, fx+0.35], [fy+fh-0.30]*2, color=_F_MID, linewidth=2, zorder=10)


def _bathroom(ax, room):
    x, y, w, h = room['x'], room['y'], room['width'], room['height']
    m = 0.20

    # Toilet — top-right
    tw = min(0.46, w*0.40); th = min(0.82, h*0.40)
    tx = x + w - m - tw;    ty = y + h - m - th
    if not _blocks_door(tx, ty, tw, th, room):
        ax.add_patch(Rectangle((tx, ty+th*0.58), tw, th*0.40, facecolor=_F_LIGHT, edgecolor=_F_MID, linewidth=1.5, zorder=8))
        ax.add_patch(patches.Ellipse((tx+tw/2, ty+th*0.28), tw*0.88, th*0.52, facecolor=_F_WHITE, edgecolor=_F_MID, linewidth=1.5, zorder=8))
        ax.add_patch(patches.Ellipse((tx+tw/2, ty+th*0.28), tw*0.76, th*0.44, facecolor=_F_WHITE, edgecolor=_F_LIGHT, linewidth=1, zorder=9))

    # Basin — top-left
    bw = min(0.55, w*0.40); bh = min(0.48, h*0.26)
    bx = x + m;              by = y + h - m - bh
    if _fits(bx, by, bw, bh, x, y, w, h) and not _blocks_door(bx, by, bw, bh, room):
        ax.add_patch(Rectangle((bx, by), bw, bh, facecolor=_F_WHITE, edgecolor=_F_MID, linewidth=1.5, zorder=8))
        ax.add_patch(patches.Ellipse((bx+bw/2, by+bh/2), bw*0.70, bh*0.65, facecolor=_F_WHITE, edgecolor=_F_LIGHT, linewidth=1, zorder=9))
        ax.plot([bx+bw/2]*2, [by+bh*0.40, by+bh*0.85], color=_F_MID, linewidth=2, zorder=10)
        ax.add_patch(Rectangle((bx, by+bh+0.05), bw, min(0.45, h*0.18), facecolor='#E8F4F8', edgecolor=_F_MID, linewidth=1.5, zorder=8))

    # Bathtub — bottom wall
    tubw = min(w-2*m, 1.5); tubh = min(0.80, h*0.32)
    if tubw > 0.8 and tubh > 0.40 and h > 2.8:
        tubx = x + w/2 - tubw/2; tuby = y + m
        if _fits(tubx, tuby, tubw, tubh, x, y, w, h) and not _blocks_door(tubx, tuby, tubw, tubh, room):
            ax.add_patch(Rectangle((tubx, tuby), tubw, tubh, facecolor=_F_WHITE, edgecolor=_F_MID, linewidth=2, zorder=8))
            ax.add_patch(Rectangle((tubx+0.08, tuby+0.08), tubw-0.16, tubh-0.16, facecolor=_F_LIGHT, edgecolor=_F_LIGHT, linewidth=1, zorder=9))


def _dining_room(ax, room):
    x, y, w, h = room['x'], room['y'], room['width'], room['height']
    m = 0.30
    tw = _s(min(w-2*m, 1.8), w, 0.55)
    th = _s(min(h-2*m, 1.0), h, 0.40)
    tx = x + w/2 - tw/2; ty = y + h/2 - th/2
    if not _fits(tx, ty, tw, th, x, y, w, h) or _blocks_door(tx, ty, tw, th, room):
        return
    ax.add_patch(Rectangle((tx, ty), tw, th, facecolor=_F_LIGHT, edgecolor=_F_EDGE, linewidth=2, zorder=8))
    for i in range(1, 4):
        ax.plot([tx+tw*i/4]*2, [ty, ty+th], color=_F_MID, linewidth=0.5, zorder=9)
    cr = 0.20
    for cx2, cy2 in [(tx+tw*0.25, ty-0.32), (tx+tw*0.75, ty-0.32),
                     (tx+tw*0.25, ty+th+0.32), (tx+tw*0.75, ty+th+0.32),
                     (tx-0.32, ty+th/2), (tx+tw+0.32, ty+th/2)]:
        if _fits(cx2-cr, cy2-cr, cr*2, cr*2, x, y, w, h) and not _blocks_door(cx2-cr, cy2-cr, cr*2, cr*2, room):
            ax.add_patch(Circle((cx2, cy2), cr, facecolor=_F_MID, edgecolor=_F_EDGE, linewidth=1.5, zorder=8))
    sbw = _s(min(w-2*m, 1.4), w, 0.50)
    sbx = x + w/2 - sbw/2
    if _fits(sbx, y+m, sbw, 0.38, x, y, w, h) and not _blocks_door(sbx, y+m, sbw, 0.38, room):
        ax.add_patch(Rectangle((sbx, y+m), sbw, 0.38, facecolor=_F_MID, edgecolor=_F_EDGE, linewidth=1.5, zorder=8))


def _study(ax, room):
    x, y, w, h = room['x'], room['y'], room['width'], room['height']
    m = 0.28
    dw = _s(min(w-2*m, 1.6), w, 0.55)
    dh = _s(0.62, h, 0.14)
    dx = x + m; dy = y + h - dh - m
    if not _fits(dx, dy, dw, dh, x, y, w, h) or _blocks_door(dx, dy, dw, dh, room):
        return
    ax.add_patch(Rectangle((dx, dy), dw, dh, facecolor=_F_LIGHT, edgecolor=_F_EDGE, linewidth=1.5, zorder=8))
    if dw > 0.80:
        mw = min(0.48, dw*0.32)
        ax.add_patch(Rectangle((dx+dw*0.28, dy+0.08), mw, 0.32, facecolor='#111', edgecolor=_F_EDGE, linewidth=1.5, zorder=9))
    chx = dx + dw/2; chy = dy - 0.44
    if _fits(chx-0.28, chy-0.28, 0.56, 0.56, x, y, w, h) and not _blocks_door(chx-0.28, chy-0.28, 0.56, 0.56, room):
        ax.add_patch(Circle((chx, chy), 0.26, facecolor=_F_MID, edgecolor=_F_EDGE, linewidth=1.5, zorder=8))
    if w > 3.0:
        sw = _s(0.38, w, 0.12); sh = _s(min(h-2*m, 2.2), h, 0.55)
        ssx = x + w - sw - m; ssy = y + m
        if _fits(ssx, ssy, sw, sh, x, y, w, h) and not _blocks_door(ssx, ssy, sw, sh, room):
            ax.add_patch(Rectangle((ssx, ssy), sw, sh, facecolor=_F_LIGHT, edgecolor=_F_EDGE, linewidth=2, zorder=8))
            n_sh = max(2, min(5, int(sh/0.44)))
            for i in range(n_sh):
                ax.plot([ssx, ssx+sw], [ssy+(sh/n_sh)*i]*2, color=_F_EDGE, linewidth=1, zorder=9)


def _entrance_hall(ax, room):
    x, y, w, h = room['x'], room['y'], room['width'], room['height']
    m = 0.22
    rw2 = _s(min(w-2*m, 1.0), w, 0.60)
    rh2 = _s(0.32, h, 0.14)
    rx2 = x + w/2 - rw2/2; ry2 = y + m
    if _fits(rx2, ry2, rw2, rh2, x, y, w, h) and not _blocks_door(rx2, ry2, rw2, rh2, room):
        ax.add_patch(Rectangle((rx2, ry2), rw2, rh2, facecolor=_F_LIGHT, edgecolor=_F_EDGE, linewidth=1.5, zorder=8))
        ax.plot([rx2, rx2+rw2], [ry2+rh2/2]*2, color=_F_EDGE, linewidth=0.8, zorder=9)
    bew = _s(min(w-2*m, 0.85), w, 0.55)
    beh = _s(0.38, h, 0.14)
    bex = x + w/2 - bew/2; bey = y + h - beh - m
    if _fits(bex, bey, bew, beh, x, y, w, h) and not _blocks_door(bex, bey, bew, beh, room):
        ax.add_patch(Rectangle((bex, bey), bew, beh, facecolor=_F_MID, edgecolor=_F_EDGE, linewidth=1.5, zorder=8))


def _storage(ax, room):
    """Storage room with shelving units"""
    x, y, w, h = room['x'], room['y'], room['width'], room['height']
    m = 0.25
    
    # Shelving units on left and right walls
    shelf_w = 0.40
    shelf_h = min(h - 2*m, 2.5)
    
    # Left shelving
    if _fits(x+m, y+m, shelf_w, shelf_h, x, y, w, h) and not _blocks_door(x+m, y+m, shelf_w, shelf_h, room):
        ax.add_patch(Rectangle((x+m, y+m), shelf_w, shelf_h, facecolor=_F_LIGHT, edgecolor=_F_EDGE, linewidth=1.5, zorder=8))
        n_shelves = max(3, min(6, int(shelf_h/0.40)))
        for i in range(n_shelves):
            ax.plot([x+m, x+m+shelf_w], [y+m+(shelf_h/n_shelves)*i]*2, color=_F_EDGE, linewidth=1, zorder=9)
    
    # Right shelving
    if _fits(x+w-shelf_w-m, y+m, shelf_w, shelf_h, x, y, w, h) and not _blocks_door(x+w-shelf_w-m, y+m, shelf_w, shelf_h, room):
        ax.add_patch(Rectangle((x+w-shelf_w-m, y+m), shelf_w, shelf_h, facecolor=_F_LIGHT, edgecolor=_F_EDGE, linewidth=1.5, zorder=8))
        n_shelves = max(3, min(6, int(shelf_h/0.40)))
        for i in range(n_shelves):
            ax.plot([x+w-shelf_w-m, x+w-m], [y+m+(shelf_h/n_shelves)*i]*2, color=_F_EDGE, linewidth=1, zorder=9)


def _balcony(ax, room):
    """Balcony with railing pattern"""
    x, y, w, h = room['x'], room['y'], room['width'], room['height']
    m = 0.15
    
    # Draw railing around perimeter
    # Top railing
    ax.plot([x+m, x+w-m], [y+h-m, y+h-m], color=_F_EDGE, linewidth=2, zorder=8)
    # Vertical posts
    n_posts = max(3, int(w / 0.8))
    for i in range(n_posts):
        px = x + m + (w-2*m) * i / (n_posts-1)
        ax.plot([px, px], [y+h-m-0.30, y+h-m], color=_F_EDGE, linewidth=1.5, zorder=8)
