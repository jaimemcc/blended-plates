"""WSGI entry point for the browser-based blended plates explorer."""

from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
FILES = {
    "/": (ROOT / "web" / "index.html", "text/html; charset=utf-8"),
    "/app.js": (ROOT / "web" / "app.js", "text/javascript; charset=utf-8"),
    "/style.css": (ROOT / "web" / "style.css", "text/css; charset=utf-8"),
    "/data/macronutrients.csv": (ROOT / "data" / "macronutrients.csv", "text/csv; charset=utf-8"),
    "/data/uk_foods_cofid.csv": (ROOT / "data" / "uk_foods_cofid.csv", "text/csv; charset=utf-8"),
    "/data/two_macro_foods.csv": (ROOT / "data" / "two_macro_foods.csv", "text/csv; charset=utf-8"),
}


def application(environ, start_response):
    """Serve the explorer's fixed set of static files."""
    if environ["REQUEST_METHOD"] not in ("GET", "HEAD"):
        start_response("405 Method Not Allowed", [("Allow", "GET, HEAD")])
        return [b"Method not allowed"]
    resource = FILES.get(environ["PATH_INFO"])
    if resource is None:
        start_response("404 Not Found", [("Content-Type", "text/plain; charset=utf-8")])
        return [b"Not found"]
    path, content_type = resource
    content = path.read_bytes()
    start_response("200 OK", [
        ("Content-Type", content_type),
        ("Content-Length", str(len(content))),
        ("X-Content-Type-Options", "nosniff"),
    ])
    return [content] if environ["REQUEST_METHOD"] == "GET" else []


if __name__ == "__main__":
    from wsgiref.simple_server import make_server

    with make_server("127.0.0.1", 8000, application) as server:
        print("Open http://127.0.0.1:8000/")
        server.serve_forever()
