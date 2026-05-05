# =============================================================================
# STUDENT 2 — Layout Generation Algorithm
# Uses AI model (RoomPredictor neural network) to determine optimal
# room proportions, then applies deterministic grid layout.
# =============================================================================

import random
from ai_model import predict_layout_params

ROOM_CATALOGUE = {
    'Entrance Hall': {'color': '#F0EDE8'},
    'Living Room':   {'color': '#FFF8DC'},
    'Dining Room':   {'color': '#FFF5E6'},
    'Kitchen':       {'color': '#FFE6E6'},
    'Master Bedroom':{'color': '#E6F3FF'},
    'Master Bathroom':{'color': '#D4F1D4'},
    'Bedroom':       {'color': '#DCF0FF'},
    'Bathroom':      {'color': '#E6FFE6'},
    'Study':         {'color': '#F0E6FF'},
    'Corridor':      {'color': '#F5F5F5'},
    'Balcony':       {'color': '#E8F5E9'},
    'Storage':       {'color': '#FFF9E6'},
}

WALL_T   = 0.30
_MIN_DIM = 2.5


def generate_layout(plot_width, plot_height, rooms, include_master=False, floors=1):
    """
    Generates floor plans using AI-predicted layout parameters.
    Supports multiple floors with optimized room distribution.

    Args:
        plot_width: Width of the plot in meters
        plot_height: Height of the plot in meters
        rooms: Total number of rooms across all floors
        include_master: If True, ensures Master Bedroom with attached bathroom
        floors: Number of floors (1-3)
    
    Returns:
        List of layouts, one per floor
    """
    mg = WALL_T + 0.05
    uw = plot_width  - 2 * mg
    uh = plot_height - 2 * mg

    # ── AI prediction ──────────────────────────────────────────────────────
    ai_params = predict_layout_params(plot_width, plot_height, rooms)

    # ── Distribute rooms across floors ────────────────────────────────────
    rooms_per_floor = _distribute_rooms_across_floors(rooms, floors, include_master)
    
    layouts = []
    for floor_num, floor_rooms in enumerate(rooms_per_floor, start=1):
        # First floor gets entrance, public areas
        # Upper floors get bedrooms, private areas
        is_ground_floor = (floor_num == 1)
        has_master_this_floor = (floor_num == 2 and include_master) or (floors == 1 and include_master)
        
        if floor_rooms <= 2:
            layout = _small(mg, mg, uw, uh, floor_rooms, has_master_this_floor, is_ground_floor)
        elif floor_rooms <= 4:
            layout = _medium(mg, mg, uw, uh, floor_rooms, ai_params, has_master_this_floor, is_ground_floor)
        else:
            layout = _full(mg, mg, uw, uh, floor_rooms, ai_params, has_master_this_floor, is_ground_floor)

        # Add floor number to each room
        for room in layout:
            room['floor'] = floor_num
        
        # Ensure required rooms for this floor
        layout = _ensure_required_rooms(layout, has_master_this_floor, is_ground_floor)

        for room in layout:
            room.setdefault('wall_measurements', {
                'width':  round(room['width'],  2),
                'height': round(room['height'], 2),
                'area':   round(room['area'],   2),
            })

        _place_doors(layout, is_ground_floor)
        _place_windows(layout, plot_width, plot_height, mg)
        
        # Add stairs for multi-floor buildings (except top floor)
        if floors > 1 and floor_num < floors:
            _add_stairs(layout, is_ground_floor)
        
        layouts.append(layout)
    
    return layouts


def _distribute_rooms_across_floors(total_rooms, floors, include_master):
    """
    Intelligently distribute rooms across floors for optimal space usage.
    
    Ground floor: Public areas (living, dining, kitchen, entrance)
    Upper floors: Private areas (bedrooms, bathrooms)
    """
    if floors == 1:
        return [total_rooms]
    
    # Calculate optimal distribution
    if floors == 2:
        # Ground floor: 40-45% of rooms (public areas)
        # First floor: 55-60% of rooms (bedrooms)
        ground_rooms = max(3, int(total_rooms * 0.42))
        first_rooms = total_rooms - ground_rooms
        
        # Ensure first floor has enough rooms for master bedroom if requested
        if include_master and first_rooms < 3:
            first_rooms = min(3, total_rooms - 2)
            ground_rooms = total_rooms - first_rooms
        
        return [ground_rooms, first_rooms]
    
    elif floors == 3:
        # Ground floor: 35% (public)
        # First floor: 40% (main bedrooms)
        # Second floor: 25% (additional bedrooms/study)
        ground_rooms = max(3, int(total_rooms * 0.35))
        first_rooms = max(3, int(total_rooms * 0.40))
        second_rooms = total_rooms - ground_rooms - first_rooms
        
        if second_rooms < 2:
            # Redistribute if top floor has too few rooms
            second_rooms = 2
            first_rooms = max(3, total_rooms - ground_rooms - second_rooms)
            ground_rooms = total_rooms - first_rooms - second_rooms
        
        return [ground_rooms, first_rooms, second_rooms]
    
    return [total_rooms]


def _add_stairs(layout, is_ground_floor):
    """Add staircase to connect floors"""
    # Find a suitable location for stairs (near entrance or corridor)
    corridor = next((r for r in layout if r['type'] == 'Corridor'), None)
    entrance = next((r for r in layout if r['type'] == 'Entrance Hall'), None)
    
    # Place stairs in corridor or entrance hall
    target = corridor if corridor else entrance
    
    if target:
        # Add stairs marker to the room
        target['has_stairs'] = True
        target['stairs_position'] = {
            'x': target['x'] + target['width'] * 0.7,
            'y': target['y'] + target['height'] * 0.3,
            'width': min(1.2, target['width'] * 0.3),
            'height': min(2.0, target['height'] * 0.4)
        }


# ── Layout strategies ──────────────────────────────────────────────────────────

def _ensure_required_rooms(layout, include_master, is_ground_floor):
    """
    Ensures the layout has required rooms based on floor type.
    
    Ground floor: Must have Kitchen and Entrance Hall
    Upper floors: Must have at least 1 Bathroom
    """
    room_types = [r['type'] for r in layout]
    
    # Ground floor requirements
    if is_ground_floor:
        has_entrance = 'Entrance Hall' in room_types
        has_kitchen = 'Kitchen' in room_types
        
        if not has_entrance:
            # Convert a room to Entrance Hall
            for room in layout:
                if room['type'] in ['Corridor', 'Storage']:
                    room['type'] = 'Entrance Hall'
                    room['color'] = ROOM_CATALOGUE['Entrance Hall']['color']
                    break
        
        if not has_kitchen:
            # Convert a Dining Room or Study to Kitchen
            for room in layout:
                if room['type'] in ['Dining Room', 'Study', 'Storage']:
                    room['type'] = 'Kitchen'
                    room['color'] = ROOM_CATALOGUE['Kitchen']['color']
                    break
    
    # Check if separate bathroom exists (not master bathroom)
    has_bathroom = 'Bathroom' in room_types
    
    # Check if Master Bedroom exists
    has_master_bedroom = 'Master Bedroom' in room_types
    has_master_bathroom = 'Master Bathroom' in room_types
    
    # If master bedroom requested and exists, subdivide it to include master bathroom inside
    if include_master and has_master_bedroom:
        for i, room in enumerate(layout):
            if room['type'] == 'Master Bedroom':
                # Subdivide master bedroom to create attached bathroom
                master_x, master_y = room['x'], room['y']
                master_w, master_h = room['width'], room['height']
                
                # Create bathroom on the right side (25% of width, min 2.0m, max 2.5m)
                bath_w = max(2.0, min(2.5, master_w * 0.25))
                bedroom_w = master_w - bath_w
                
                # Only subdivide if bedroom remains large enough
                if bedroom_w >= 3.5:
                    # Update master bedroom dimensions
                    room['width'] = bedroom_w
                    room['area'] = round(bedroom_w * master_h, 2)
                    
                    # If Master Bathroom already exists in grid, remove it
                    if has_master_bathroom:
                        layout[:] = [r for r in layout if r['type'] != 'Master Bathroom']
                    
                    # Create master bathroom inside
                    master_bath = _room(master_x + bedroom_w, master_y, bath_w, master_h, 'Master Bathroom')
                    master_bath['is_ensuite'] = True  # Mark as attached bathroom
                    layout.insert(i + 1, master_bath)
                    has_master_bathroom = True
                break
    
    # Ensure at least one separate bathroom exists (not master bathroom)
    if not has_bathroom:
        # Convert a Study, extra Bedroom, or Dining Room to Bathroom
        for room in layout:
            if room['type'] in ['Study', 'Bedroom', 'Dining Room', 'Storage']:
                room['type'] = 'Bathroom'
                room['color'] = ROOM_CATALOGUE['Bathroom']['color']
                has_bathroom = True
                break
        
        # If still no bathroom, convert Living Room (last resort)
        if not has_bathroom and not is_ground_floor:
            for room in layout:
                if room['type'] == 'Living Room':
                    room['type'] = 'Bathroom'
                    room['color'] = ROOM_CATALOGUE['Bathroom']['color']
                    has_bathroom = True
                    break
    
    return layout


def _small(x, y, w, h, rooms, include_master=False, is_ground_floor=True):
    if rooms == 1:
        room_type = 'Entrance Hall' if is_ground_floor else 'Bedroom'
        return [_room(x, y, w, h, room_type)]
    
    eh_h = max(_MIN_DIM, min(h * 0.35, 5.0))
    
    if is_ground_floor:
        return [
            _room(x, y,       w, eh_h,     'Entrance Hall'),
            _room(x, y+eh_h,  w, h - eh_h, 'Living Room'),
        ]
    else:
        return [
            _room(x, y,       w, eh_h,     'Bedroom'),
            _room(x, y+eh_h,  w, h - eh_h, 'Bathroom'),
        ]


def _medium(x, y, w, h, rooms, ai_params=None, include_master=False, is_ground_floor=True):
    """3–4 rooms: public bottom + private top, no corridor."""
    if ai_params:
        # Use AI ratio but clamp so both rows are usable
        raw = _clamp(ai_params['pub_ratio'], 0.35, 0.55)
        eh_frac = _clamp(ai_params['eh_width'], 0.18, 0.32)
    else:
        raw, eh_frac = 0.45, 0.25

    pub_h  = _clamp(h * raw, _MIN_DIM * 1.5, h * 0.55)
    priv_h = h - pub_h

    if priv_h < _MIN_DIM * 1.5:
        priv_h = _MIN_DIM * 1.5
        pub_h  = h - priv_h

    eh_w = _clamp(w * eh_frac, _MIN_DIM, 4.0)
    eh_x = x + w / 2 - eh_w / 2

    pub = [_room(eh_x, y, eh_w, pub_h, 'Entrance Hall' if is_ground_floor else 'Bedroom')]
    
    # Add variety to public/private rooms based on floor
    if is_ground_floor:
        left_rooms = ['Living Room', 'Dining Room', 'Study']
        right_rooms = ['Kitchen', 'Dining Room', 'Storage']
    else:
        left_rooms = ['Bedroom', 'Study', 'Bedroom']
        right_rooms = ['Bedroom', 'Bathroom', 'Study']
    
    random.shuffle(left_rooms)
    random.shuffle(right_rooms)
    
    lw = eh_x - x
    rw = (x + w) - (eh_x + eh_w)
    if lw >= _MIN_DIM:
        pub.append(_room(x, y, lw, pub_h, left_rooms[0]))
    if rw >= _MIN_DIM:
        pub.append(_room(eh_x + eh_w, y, rw, pub_h, right_rooms[0]))

    n_priv = max(1, rooms - len(pub))
    
    # Determine room types for private area with some variety
    priv_types = []
    if include_master:
        priv_types.append('Master Bedroom')
    
    # Add variety to room types
    room_pool = ['Bedroom', 'Bedroom', 'Bathroom', 'Study', 'Storage']
    random.shuffle(room_pool)
    priv_types.extend(room_pool)
    
    priv = _hgrid(x, y + pub_h, w, priv_h, n_priv, priv_types)
    return pub + priv


def _full(x, y, w, h, rooms, ai_params=None, include_master=False, is_ground_floor=True):
    """5+ rooms with corridor. Uses AI-predicted proportions."""
    corr_h = 1.3

    # Use AI params but clamp so rows always fit and are reasonable height
    if ai_params:
        raw_pub  = ai_params['pub_ratio']
        raw_priv = ai_params['priv_ratio']
        eh_frac       = _clamp(ai_params['eh_width'], 0.15, 0.28)
        bath_cap_frac = _clamp(ai_params['bath_cap'],  0.15, 0.35)
    else:
        raw_pub, raw_priv = 0.40, 0.45
        eh_frac, bath_cap_frac = 0.20, 0.25

    # Normalise pub+priv so they fill exactly h - corr_h
    usable = h - corr_h
    total  = raw_pub + raw_priv
    pub_h  = _clamp((raw_pub  / total) * usable, _MIN_DIM * 1.5, usable * 0.55)
    priv_h = _clamp(usable - pub_h,               _MIN_DIM * 1.5, usable * 0.65)
    # Final adjustment if still doesn't fit
    if pub_h + priv_h > usable:
        pub_h  = usable * 0.45
        priv_h = usable * 0.55

    corr_y = y + pub_h
    priv_y = corr_y + corr_h

    # ── Public bottom row ──────────────────────────────────────────────────
    n_pub  = _clamp_int((rooms + 1) // 2, 3, 6)
    n_priv = rooms - n_pub

    eh_w = _clamp(w * eh_frac, _MIN_DIM, 3.5)
    eh_x = x + w / 2 - eh_w / 2

    left_w  = eh_x - x
    right_w = (x + w) - (eh_x + eh_w)
    n_left  = max(1, (n_pub - 1) // 2)
    n_right = max(1, n_pub - 1 - n_left)

    pub = [_room(eh_x, y, eh_w, pub_h, 'Entrance Hall' if is_ground_floor else 'Corridor')]
    
    # Add variety to public rooms based on floor type
    if is_ground_floor:
        left_rooms = ['Living Room', 'Dining Room', 'Study']
        right_rooms = ['Kitchen', 'Dining Room', 'Storage']
    else:
        left_rooms = ['Bedroom', 'Study', 'Bedroom']
        right_rooms = ['Bedroom', 'Study', 'Storage']
    
    random.shuffle(left_rooms)
    random.shuffle(right_rooms)
    
    if left_w >= _MIN_DIM:
        pub += _hgrid(x, y, left_w, pub_h, n_left, left_rooms)
    if right_w >= _MIN_DIM:
        pub += _hgrid(eh_x + eh_w, y, right_w, pub_h, n_right, right_rooms)

    corr = [_room(x, corr_y, w, corr_h, 'Corridor')]

    n_priv = max(1, n_priv)
    # Set absolute maximum for bathrooms (2.5m)
    bath_max = 2.5
    
    # Determine room types for private area with variety
    priv_types = []
    if include_master:
        priv_types.extend(['Master Bedroom', 'Master Bathroom'])
    
    # Add variety - shuffle room types for different layouts each time
    room_pool = ['Bedroom', 'Bathroom', 'Bedroom', 'Study', 'Bedroom', 'Bathroom', 'Storage']
    random.shuffle(room_pool)
    priv_types.extend(room_pool)
    
    priv = _hgrid_bath_cap(x, priv_y, w, priv_h, n_priv, priv_types, bath_max=bath_max)

    return pub + corr + priv


# ── Grid helpers ───────────────────────────────────────────────────────────────

def _hgrid(x, y, w, h, n, types):
    """n rooms side-by-side with equal widths."""
    if n <= 0:
        return []
    cw = w / n
    return [_room(x + i * cw, y, cw, h, types[i % len(types)])
            for i in range(n)]


def _hgrid_bath_cap(x, y, w, h, n, types, bath_max=3.0):
    """Like _hgrid but caps Bathroom and Master Bathroom width at 2.5 m."""
    if n <= 0:
        return []
    assigned = [types[i % len(types)] for i in range(n)]
    base_w   = w / n
    bath_max = 2.5  # Reduced from 3.0 to make bathrooms smaller
    widths   = []
    saved    = 0.0

    for t in assigned:
        if t in ['Bathroom', 'Master Bathroom'] and base_w > bath_max:
            widths.append(bath_max)
            saved += base_w - bath_max
        else:
            widths.append(base_w)

    non_bath = [i for i, t in enumerate(assigned) if t not in ['Bathroom', 'Master Bathroom']]
    if non_bath and saved > 0.001:
        extra = saved / len(non_bath)
        for i in non_bath:
            widths[i] += extra

    result = []
    cx = x
    for t, rw in zip(assigned, widths):
        result.append(_room(cx, y, rw, h, t))
        cx += rw
    return result


def _room(x, y, w, h, rtype):
    rt = ROOM_CATALOGUE[rtype]
    return {
        'x': round(x, 3), 'y': round(y, 3),
        'width': round(w, 3), 'height': round(h, 3),
        'type': rtype, 'color': rt['color'],
        'area': round(w * h, 2),
        'doors': [], 'windows': [],
        'wall_measurements': {},
    }


def _clamp(v, lo, hi):
    return max(lo, min(hi, v))


def _clamp_int(v, lo, hi):
    return max(lo, min(hi, int(v)))


# ── Door placement ─────────────────────────────────────────────────────────────

def _place_doors(layout, is_ground_floor=True):
    TOL    = 0.20
    DOOR_W = 0.9
    corr   = next((r for r in layout if r['type'] == 'Corridor'),      None)
    entry  = next((r for r in layout if r['type'] == 'Entrance Hall'), None)

    for room in layout:
        if room['type'] == 'Corridor':
            continue

        rtype = room['type']
        rx, ry, rw, rh = room['x'], room['y'], room['width'], room['height']
        dw = 0.8 if rtype in ['Bathroom', 'Master Bathroom'] else DOOR_W

        # Entrance Hall: door on bottom wall (faces gate) + door to interior (ground floor only)
        if rtype == 'Entrance Hall' and is_ground_floor:
            # External door
            room['doors'].append({
                'x': rx + rw/2 - dw/2, 'y': ry,
                'width': dw, 'wall': 'bottom',
            })
            # Internal door - try to connect to corridor or adjacent room
            placed = False
            if corr:
                placed = _try_door(room, corr, dw, TOL)
            if not placed:
                # Try to connect to any adjacent room
                for other in layout:
                    if other is room or other['type'] in ['Corridor', 'Entrance Hall']:
                        continue
                    if _try_door(room, other, dw, TOL):
                        break
            continue

        # Master Bathroom (ensuite): MUST connect to Master Bedroom only
        if rtype == 'Master Bathroom' and room.get('is_ensuite'):
            master_bed = next((r for r in layout if r['type'] == 'Master Bedroom'), None)
            if master_bed:
                _try_door(room, master_bed, dw, TOL)
            continue

        # Other rooms: corridor wall → entry wall → any neighbour
        placed = False
        for target in [corr, entry]:
            if target and not placed:
                placed = _try_door(room, target, dw, TOL)

        if not placed:
            public = {'Living Room', 'Dining Room', 'Kitchen', 'Entrance Hall'}
            for other in sorted(layout, key=lambda r: 0 if r['type'] in public else 1):
                if other is room or other['type'] == 'Corridor':
                    continue
                if _try_door(room, other, dw, TOL):
                    placed = True
                    break

        if not placed:
            room['doors'].append({
                'x': rx + rw/2 - dw/2, 'y': ry,
                'width': dw, 'wall': 'bottom',
            })


def _try_door(room, other, dw, tol):
    rx, ry, rw, rh = room['x'], room['y'], room['width'], room['height']
    ox, oy, ow, oh = other['x'], other['y'], other['width'], other['height']

    def mid_h(a0, a1, b0, b1):
        lo, hi = max(a0, b0), min(a1, b1)
        if hi - lo < dw + 0.5:
            return None
        return max(a0+0.3, min(a1-dw-0.3, (lo+hi)/2 - dw/2))

    def mid_v(a0, a1, b0, b1):
        lo, hi = max(a0, b0), min(a1, b1)
        if hi - lo < dw + 0.5:
            return None
        return max(a0+0.3, min(a1-dw-0.3, (lo+hi)/2 - dw/2))

    if abs((ry+rh) - oy) < tol:
        dx = mid_h(rx, rx+rw, ox, ox+ow)
        if dx is not None:
            room['doors'].append({'x': dx, 'y': ry+rh, 'width': dw, 'wall': 'top'})
            return True
    if abs(ry - (oy+oh)) < tol:
        dx = mid_h(rx, rx+rw, ox, ox+ow)
        if dx is not None:
            room['doors'].append({'x': dx, 'y': ry, 'width': dw, 'wall': 'bottom'})
            return True
    if abs((rx+rw) - ox) < tol:
        dy = mid_v(ry, ry+rh, oy, oy+oh)
        if dy is not None:
            room['doors'].append({'x': rx+rw, 'y': dy, 'width': dw, 'wall': 'right'})
            return True
    if abs(rx - (ox+ow)) < tol:
        dy = mid_v(ry, ry+rh, oy, oy+oh)
        if dy is not None:
            room['doors'].append({'x': rx, 'y': dy, 'width': dw, 'wall': 'left'})
            return True
    return False


# ── Window placement ───────────────────────────────────────────────────────────

def _place_windows(layout, plot_width, plot_height, mg):
    TOL   = 0.25
    WIN_W = 1.2
    WIN_H = 1.0
    NO_WIN = {'Corridor', 'Bathroom', 'Master Bathroom', 'Entrance Hall'}

    for room in layout:
        rx, ry, rw, rh = room['x'], room['y'], room['width'], room['height']
        if room['type'] in NO_WIN:
            continue

        # Top exterior wall
        if (ry + rh) >= (plot_height - mg - TOL):
            wx = max(rx+0.3, min(rx+rw-WIN_W-0.3, rx+rw/2-WIN_W/2))
            room['windows'].append({'x': wx, 'y': ry+rh,
                                    'width': WIN_W, 'orientation': 'top'})
        # Left exterior wall
        if rx <= mg + TOL:
            wy = max(ry+0.3, min(ry+rh-WIN_H-0.3, ry+rh/2-WIN_H/2))
            room['windows'].append({'x': rx, 'y': wy,
                                    'height': WIN_H, 'orientation': 'left'})
        # Right exterior wall
        if (rx + rw) >= (plot_width - mg - TOL):
            wy = max(ry+0.3, min(ry+rh-WIN_H-0.3, ry+rh/2-WIN_H/2))
            room['windows'].append({'x': rx+rw, 'y': wy,
                                    'height': WIN_H, 'orientation': 'right'})
