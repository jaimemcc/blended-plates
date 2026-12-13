import io
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from wsgiref.util import setup_testing_defaults

from web import app as web_app


class WebAppTests(unittest.TestCase):
    def request(self, path, method="GET"):
        environ = {}
        setup_testing_defaults(environ)
        environ.update(PATH_INFO=path, REQUEST_METHOD=method, **{"wsgi.input": io.BytesIO()})
        response = {}

        def start_response(status, headers):
            response.update(status=status, headers=dict(headers))

        body = b"".join(web_app.application(environ, start_response))
        return response, body

    def test_serves_browser_assets_and_food_sets(self):
        for path, content_type in (
            ("/", "text/html"),
            ("/app.js", "text/javascript"),
            ("/style.css", "text/css"),
            ("/data/macronutrients.csv", "text/csv"),
            ("/data/uk_foods_cofid.csv", "text/csv"),
            ("/data/two_macro_foods.csv", "text/csv"),
        ):
            with self.subTest(path=path):
                response, body = self.request(path)
                self.assertEqual(response["status"], "200 OK")
                self.assertTrue(response["headers"]["Content-Type"].startswith(content_type))
                self.assertEqual(int(response["headers"]["Content-Length"]), len(body))
                self.assertTrue(body)
                head, head_body = self.request(path, "HEAD")
                self.assertEqual(head["headers"]["Content-Length"], str(len(body)))
                self.assertEqual(head_body, b"")

    def test_rejects_other_paths_and_uploads(self):
        for path in ("/web_app.py", "/data/../web_app.py", "/data/photo_manifest.csv", "/unknown"):
            self.assertEqual(self.request(path)[0]["status"], "404 Not Found")
        self.assertEqual(self.request("/", "POST")[0]["status"], "405 Method Not Allowed")

    def test_pythonanywhere_entry_point_from_other_directory(self):
        source = Path(__file__).resolve().parents[1]
        code = """
import sys
from wsgiref.util import setup_testing_defaults
path = sys.argv[1]
if path not in sys.path:
    sys.path.insert(0, path)
from server import application
for url in ("/", "/app.js", "/style.css", "/data/macronutrients.csv",
            "/data/two_macro_foods.csv", "/data/uk_foods_cofid.csv"):
    environ = {}
    setup_testing_defaults(environ)
    environ["PATH_INFO"] = url
    response = {}
    def start_response(status, headers):
        response["status"] = status
    body = b"".join(application(environ, start_response))
    assert response["status"] == "200 OK" and body, (url, response)
"""
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory) / "project"
            project.mkdir()
            shutil.copy2(source / "server.py", project / "server.py")
            (project / "data").mkdir()
            for name in ("macronutrients.csv", "two_macro_foods.csv", "uk_foods_cofid.csv"):
                shutil.copy2(source / "data" / name, project / "data" / name)
            shutil.copytree(source / "web", project / "web",
                            ignore=shutil.ignore_patterns("__pycache__"))
            result = subprocess.run(
                [sys.executable, "-I", "-c", code, str(project)],
                cwd=directory, text=True, capture_output=True, check=False,
            )
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
