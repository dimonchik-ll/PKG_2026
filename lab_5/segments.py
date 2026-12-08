from dataclasses import dataclass

EPS = 1e-7
LEFT, RIGHT, BOTTOM, TOP = 1, 2, 4, 8


@dataclass
class Statistics:
    products: int = 0
    divisions: int = 0
    rejected: int = 0


def region_code(point, window):
    x, y = point
    left, bottom, right, top = window
    code = 0
    if x < left - EPS:
        code |= LEFT
    if x > right + EPS:
        code |= RIGHT
    if y < bottom - EPS:
        code |= BOTTOM
    if y > top + EPS:
        code |= TOP
    return code


def midpoint_clip(start, end, window, stats):
    stack = [(start, end)]
    first = last = None
    while stack:
        a, b = stack.pop()
        ca, cb = region_code(a, window), region_code(b, window)
        if ca & cb:
            continue
        if ca | cb:
            length = max(abs(a[0] - b[0]), abs(a[1] - b[1]))
            if length > EPS:
                middle = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                stats.divisions += 2
                stack.extend([(middle, b), (a, middle)])
                continue
            if ca and cb:
                continue
            if ca:
                a = b
            elif cb:
                b = a
        if first is None:
            first = a
        last = b
    if first is not None:
        return first, last


def cohen_clip(start, end, window, stats):
    a, b = start, end
    left, bottom, right, top = window
    while True:
        ca, cb = region_code(a, window), region_code(b, window)
        if not (ca | cb):
            return a, b
        if ca & cb:
            return None
        code = ca or cb
        dx, dy = b[0] - a[0], b[1] - a[1]
        if code & (TOP | BOTTOM):
            y = top if code & TOP else bottom
            if abs(dy) <= EPS:
                y = min(top, max(bottom, (b if ca else a)[1]))
                x = (b if ca else a)[0]
            else:
                x = a[0] + dx * ((y - a[1]) / dy)
                stats.products += 1
                stats.divisions += 1
        else:
            x = right if code & RIGHT else left
            if abs(dx) <= EPS:
                x = min(right, max(left, (b if ca else a)[0]))
                y = (b if ca else a)[1]
            else:
                y = a[1] + dy * ((x - a[0]) / dx)
                stats.products += 1
                stats.divisions += 1
        if ca:
            a = (x, y)
        else:
            b = (x, y)


def liang_clip(start, end, window, stats):
    x, y = start
    dx, dy = end[0] - x, end[1] - y
    left, bottom, right, top = window
    enter, leave = 0.0, 1.0
    for p, q in ((-dx, x-left), (dx, right-x), (-dy, y-bottom), (dy, top-y)):
        if abs(p) <= EPS:
            if q < -EPS and q - p < -EPS:
                return None
            continue
        ratio = q / p
        stats.divisions += 1
        if p < 0:
            enter = max(enter, ratio)
        else:
            leave = min(leave, ratio)
    tolerance = EPS / max(abs(dx), abs(dy), EPS)
    stats.divisions += 1
    if enter > leave + tolerance:
        return None
    enter = min(1.0, max(0.0, enter))
    leave = max(enter, min(1.0, leave))
    stats.products += 4
    return (x + enter*dx, y + enter*dy), (x + leave*dx, y + leave*dy)


METHODS = {"midpoint": midpoint_clip, "cohen": cohen_clip, "liang": liang_clip}


def snap_to_window(point, window):
    x, y = point
    left, bottom, right, top = window
    if abs(x-left) <= EPS:
        x = left
    elif abs(x-right) <= EPS:
        x = right
    if abs(y-bottom) <= EPS:
        y = bottom
    elif abs(y-top) <= EPS:
        y = top
    return x, y


def clip_segments(segments, window, method):
    visible = []
    stats = Statistics()
    for start, end in segments:
        if region_code(start, window) & region_code(end, window):
            stats.rejected += 1
            continue
        result = METHODS[method](start, end, window, stats)
        if result is not None:
            visible.append(tuple(snap_to_window(point, window) for point in result))
    return visible, vars(stats)
