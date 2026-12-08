import json
import math
import mimetypes
import random
from pathlib import Path
from time import perf_counter
from wsgiref.simple_server import make_server

from polygons import is_convex, signed_area, sutherland_hodgman, weiler_atherton
from segments import EPS, clip_segments

ROOT = Path(__file__).parent
WINDOW = [-4, -3, 4, 3]
EXAMPLES = {
    "Отрезки и границы": {"segments": [
        [[-8, -4], [8, 4]], [[-7, 3], [6, 3]], [[-4, -3], [-4, -3]],
        [[-8, 5], [-5, 6]], [[2, -6], [2, 5]], [[-8, 1], [0, -7]]]},
    "Выпуклый многоугольник": {"rings": [[[-7, 0], [0, -5], [7, 0], [0, 5]]]},
    "Распад на две части": {"rings": [[[-6,-5],[6,-5],[6,5],[2,5],[2,-4],[-2,-4],[-2,5],[-6,5]]]},
    "Внутреннее отверстие": {"rings": [
        [[-7,-5],[7,-5],[7,5],[-7,5]], [[-2,-1],[-2,1],[2,1],[2,-1]]]},
    "Самопересечение": {"rings": [[[-6,-4],[6,4],[-6,4],[6,-4]]]},
    "Ребро через вершину": {"rings": [[[-7,0],[-1,-6],[5,0],[-1,6]]]},
}


def validate(scene):
    window = scene["window"]
    if len(window) != 4:
        raise ValueError("Окно задаётся четырьмя числами.")
    def coordinate(v):
        return type(v) in (float, int) and math.isfinite(v) and abs(v) <= 1e7
    if not all(map(coordinate, window)):
        raise ValueError("Допустимы конечные координаты от −10⁷ до 10⁷.")
    if window[2]-window[0] <= EPS or window[3]-window[1] <= EPS:
        raise ValueError("У окна должны быть положительные ширина и высота.")
    polygon = "rings" in scene
    items = scene["rings"] if polygon else scene["segments"]
    if polygon and sum(map(len, items)) > 180:
        raise ValueError("Для интерактивного примера используйте до 180 вершин.")
    if not polygon and len(items) > 5000:
        raise ValueError("Для интерактивного графика используйте до 5000 отрезков.")
    for item in items:
        if (polygon and len(item) < 3) or (not polygon and len(item) != 2):
            raise ValueError("Проверьте число точек в контуре или отрезке.")
        if any(len(p) != 2 or not all(map(coordinate, p)) for p in item):
            raise ValueError("Каждая точка задаётся парой допустимых координат.")


def calculate(scene):
    validate(scene)
    window = scene["window"]
    if "rings" in scene:
        if scene["method"] == "sutherland":
            if len(scene["rings"]) != 1:
                raise ValueError("Для базового метода выберите один выпуклый контур.")
            ring = scene["rings"][0]
            if not is_convex(ring):
                raise ValueError("Для этого контура выберите Уайлера–Атертона.")
            rings = sutherland_hodgman(ring, window)
        else:
            rings = weiler_atherton(scene["rings"], window)
        areas = [signed_area(ring) for ring in rings]
        if scene["method"] == "sutherland":
            areas = list(map(abs, areas))
        return {"rings": rings, "parts": sum(a > EPS**2 for a in areas),
                "holes": sum(a < -EPS**2 for a in areas)}
    visible, stats = clip_segments(scene["segments"], window, scene["method"])
    return {"segments": visible, **stats}


def benchmark(seed):
    rng = random.Random(seed)
    result = {}
    for method in ("cohen", "liang"):
        result[method] = dict(products=0, divisions=0, rejected=0, visible=0, seconds=0)
    for frame in range(50):
        shift = 12 * math.sin(frame / 8)
        window = (shift-8, -8, shift+8, 8)
        batch = []
        for _ in range(10000):
            x, y = rng.uniform(-60,60), rng.uniform(-60,60)
            batch.append(((x,y), (x+rng.uniform(-15,15), y+rng.uniform(-15,15))))
        for method, row in result.items():
            start = perf_counter()
            visible, stats = clip_segments(batch, window, method)
            row["seconds"] += perf_counter() - start
            row["visible"] += len(visible)
            for key, value in stats.items():
                row[key] += value
    return result


def app(environ, start_response):
    path = environ["PATH_INFO"]
    status = "200 OK"
    mime = "application/json"
    try:
        if path in ("/", "/style.css", "/editor.js"):
            filename = ROOT / ("templates/index.html" if path == "/" else "static"+path)
            mime = mimetypes.guess_type(filename)[0]
            body = filename.read_bytes()
        elif path == "/examples":
            body = json.dumps(EXAMPLES).encode()
        elif path in ("/clip", "/benchmark") and environ["REQUEST_METHOD"] == "POST":
            length = int(environ.get("CONTENT_LENGTH") or 0)
            if length > 2_000_000:
                raise ValueError("Слишком большой запрос.")
            data = json.loads(environ["wsgi.input"].read(length))
            result = benchmark(int(data["seed"])) if path == "/benchmark" else calculate(data)
            body = json.dumps(result, allow_nan=False).encode()
        else:
            status, body = "404 Not Found", b"{}"
    except (ValueError, KeyError, TypeError, IndexError, OverflowError) as error:
        status = "400 Bad Request"
        body = json.dumps({"error": str(error)}).encode()
    start_response(status, [("Content-Type", mime+"; charset=utf-8"), ("Content-Length", str(len(body)))])
    return [body]


if __name__ == "__main__":
    print("Откройте http://localhost:8000", flush=True)
    with make_server("127.0.0.1", 8000, app) as server:
        server.serve_forever()
