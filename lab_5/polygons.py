from collections import defaultdict
from math import atan2, dist, hypot, tau

from segments import EPS


def cross(a, b):
    return a[0]*b[1] - a[1]*b[0]


def difference(a, b):
    return a[0] - b[0], a[1] - b[1]


def edges(ring):
    return zip(ring, ring[1:] + ring[:1])


def rectangle(window):
    left, bottom, right, top = window
    return [(left, bottom), (right, bottom), (right, top), (left, top)]


def inside(point, rings):
    x, y = point
    result = False
    for ring in rings:
        for a, b in edges(ring):
            if (a[1] > y) != (b[1] > y):
                hit = a[0] + (y-a[1]) * (b[0]-a[0]) / (b[1]-a[1])
                if hit > x:
                    result = not result
    return result


def distance_to_edge(point, a, b):
    dx, dy = difference(b, a)
    length = hypot(dx, dy)
    if length <= EPS:
        return dist(a, point)
    t = ((point[0]-a[0])*dx + (point[1]-a[1])*dy) / length**2
    t = max(0, min(1, t))
    return dist(point, (a[0]+t*dx, a[1]+t*dy))


def is_convex(ring):
    direction = 0
    sides = list(edges(ring))
    for i, (a, b) in enumerate(sides):
        length = dist(a, b)
        if length <= EPS:
            return False
        turn = cross(difference(b, a), difference(ring[(i+2) % len(ring)], b))
        if abs(turn) > EPS * length:
            sign = 1 if turn > 0 else -1
            if direction and direction != sign:
                return False
            direction = sign
        for j in range(i+2, len(sides)):
            if i == 0 and j == len(sides)-1:
                continue
            if intersections(a, b, *sides[j]):
                return False
    return direction != 0


def intersections(a, b, c, d):
    u, v = difference(b, a), difference(d, c)
    delta = difference(c, a)
    length_u, length_v = dist(a, b), dist(c, d)
    denominator = cross(u, v)
    if abs(denominator) <= EPS * min(length_u, length_v):
        return [p for p in (a, b, c, d)
                if distance_to_edge(p, a, b) <= EPS and distance_to_edge(p, c, d) <= EPS]
    t = cross(delta, v) / denominator
    s = cross(delta, u) / denominator
    if -EPS/length_u <= t <= 1+EPS/length_u and -EPS/length_v <= s <= 1+EPS/length_v:
        return [(a[0]+t*u[0], a[1]+t*u[1])]
    return []


def split_contours(rings):
    segments = [(a, b) for ring in rings for a, b in edges(ring) if dist(a, b) > EPS]
    cuts = [[a, b] for a, b in segments]
    for i, (a, b) in enumerate(segments):
        for j in range(i):
            points = intersections(a, b, *segments[j])
            cuts[i].extend(points)
            cuts[j].extend(points)

    nodes = []
    def node_id(point):
        for index, other in enumerate(nodes):
            if dist(point, other) <= EPS:
                return index
        nodes.append(point)
        return len(nodes)-1

    pieces = set()
    for (a, b), points in zip(segments, cuts):
        indices = [node_id(p) for p in sorted(points, key=lambda p: dist(a, p))]
        for start, end in zip(indices, indices[1:]):
            if start != end:
                pieces.add(tuple(sorted((start, end))))
    return nodes, pieces, segments


def weiler_atherton(subject, window):
    clipper = [rectangle(window)]
    nodes, pieces, segments = split_contours(subject + clipper)
    outgoing = defaultdict(list)
    unused = set()
    for start, end in pieces:
        a, b = nodes[start], nodes[end]
        dx, dy = difference(b, a)
        length = dist(a, b)
        middle = ((a[0]+b[0])/2, (a[1]+b[1])/2)
        clearance = length/2
        for c, d in segments:
            gap = distance_to_edge(middle, c, d)
            if gap > EPS:
                clearance = min(clearance, gap)
        offset = clearance / (4*length)
        left = (middle[0]-dy*offset, middle[1]+dx*offset)
        right = (middle[0]+dy*offset, middle[1]-dx*offset)
        left_in = inside(left, subject) and inside(left, clipper)
        right_in = inside(right, subject) and inside(right, clipper)
        if left_in == right_in:
            continue
        if right_in:
            start, end = end, start
        outgoing[start].append(end)
        unused.add((start, end))

    rings = []
    while unused:
        start, end = min(unused)
        first = (start, end)
        ring = []
        while (start, end) in unused:
            unused.remove((start, end))
            ring.append(nodes[start])
            a, b = nodes[start], nodes[end]
            reverse = atan2(a[1]-b[1], a[0]-b[0])
            def turn(index):
                x, y = nodes[index]
                return (reverse - atan2(y-b[1], x-b[0])) % tau
            if not outgoing[end]:
                break
            start, end = end, min(outgoing[end], key=turn)
        if (start, end) == first and len(ring) >= 3:
            rings.append(ring)
    return rings


def sutherland_hodgman(ring, window):
    result = list(ring)
    for axis, bound, sign in ((0, window[0], 1), (0, window[2], -1),
                              (1, window[1], 1), (1, window[3], -1)):
        source, result = result, []
        for a, b in edges(source):
            a_inside = sign*(a[axis]-bound) >= -EPS
            b_inside = sign*(b[axis]-bound) >= -EPS
            if a_inside != b_inside:
                t = max(0, min(1, (bound-a[axis])/(b[axis]-a[axis])))
                result.append((a[0]+t*(b[0]-a[0]), a[1]+t*(b[1]-a[1])))
            if b_inside:
                result.append(b)
    return [result] if len(result) >= 3 else []


def signed_area(ring):
    return sum(cross(a, b) for a, b in edges(ring))/2
