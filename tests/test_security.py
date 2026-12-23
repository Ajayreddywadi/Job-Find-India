"""Regression tests for the security fixes."""
import io
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile

import openpyxl
import pytest
from flask.testing import FlaskClient

from api import app
from exporter import DataExporter


def run_python(code, **env):
    base = {k: v for k, v in os.environ.items() if k not in ("SECRET_KEY", "APP_ENV")}
    return subprocess.run([sys.executable, "-c", code], env={**base, **env}, capture_output=True, text=True)


def test_secret_key_is_random_without_env():
    code = "from config.settings import SECRET_KEY; print(SECRET_KEY)"
    first, second = run_python(code).stdout, run_python(code).stdout
    assert len(first.strip()) == 64 and first != second


def test_production_refuses_to_start_without_secret_key():
    result = run_python("import config.settings", APP_ENV="production")
    assert result.returncode != 0 and "SECRET_KEY must be set" in result.stderr


def test_session_cookie_flags_in_production():
    code = ("from api import app; c = app.config; "
            "print(c['SESSION_COOKIE_SECURE'], c['SESSION_COOKIE_HTTPONLY'], c['SESSION_COOKIE_SAMESITE'])")
    result = run_python(code, APP_ENV="production", SECRET_KEY="x" * 64)
    assert result.stdout.split()[-3:] == ["True", "True", "Lax"]


def test_frontend_calls_api_on_the_same_hostname():
    html = open("index.html", encoding="utf-8").read()
    assert "`http://${window.location.hostname || 'localhost'}:5000`" in html


def test_cors_allows_only_listed_origins():
    client = app.test_client()
    good = client.get("/api/auth/me", headers={"Origin": "http://localhost:8000"})
    bad = client.get("/api/auth/me", headers={"Origin": "http://evil.example"})
    assert good.headers["Access-Control-Allow-Origin"] == "http://localhost:8000"
    assert "Access-Control-Allow-Origin" not in bad.headers


@pytest.mark.parametrize("method,path", [
    ("post", "/api/auth/register"), ("post", "/api/auth/login"), ("post", "/api/auth/logout"),
    ("put", "/api/auth/profile"), ("post", "/api/resume/parse"), ("post", "/api/resume/recommend"),
])
def test_requests_without_or_with_wrong_token_are_rejected(method, path):
    client = FlaskClient(app, app.response_class)  # plain client: adds no token
    assert getattr(client, method)(path).status_code == 403
    client.get("/api/auth/csrf")
    assert getattr(client, method)(path, headers={"X-CSRF-Token": "wrong"}).status_code == 403


def test_repeated_failed_logins_are_limited():
    client = app.test_client()
    body = {"email": "nobody@example.com", "password": "wrongpass"}
    codes = [client.post("/api/auth/login", json=body).status_code for _ in range(6)]
    assert codes == [401] * 5 + [429]


@pytest.mark.parametrize("name,data,status", [
    ("cv.pdf", b"not a pdf", 400),
    ("cv.docx", b"not a zip", 400),
    ("cv.pdf", b"%PDF-" + b"a" * (5 * 1024 * 1024), 413),
])
def test_bad_or_oversized_uploads_are_rejected(name, data, status):
    response = app.test_client().post("/api/resume/parse", data={"resume": (io.BytesIO(data), name)})
    assert response.status_code == status


def test_docx_that_unpacks_too_large_is_rejected():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("word/document.xml", b"0" * (21 * 1024 * 1024))
    buffer.seek(0)
    response = app.test_client().post("/api/resume/parse", data={"resume": (buffer, "cv.docx")})
    assert response.status_code == 400


def run_js(names, expression):
    """Run functions taken from index.html in Node (skipped if Node is missing)."""
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not installed")
    html = open("index.html", encoding="utf-8").read()
    code = "".join(re.search(rf"^    function {n}\(.*?^    }}$", html, re.M | re.S).group(0) + "\n" for n in names)
    result = subprocess.run([node, "-e", code + f"console.log(JSON.stringify({expression}))"],
                            capture_output=True, text=True, check=True)
    return json.loads(result.stdout)


def test_job_date_is_escaped():
    html = open("index.html", encoding="utf-8").read()
    assert '<span class="jc-date">\' + esc(date) + ' in html


def test_recent_searches_are_not_placed_in_inline_handlers():
    html = open("index.html", encoding="utf-8").read()
    assert "quickSearch('${" not in html
    assert "b.onclick = () => quickSearch(history[i])" in html


def test_only_http_links_are_used():
    urls = '["https://a.com", "HTTP://a.com", "javascript:alert(1)", " data:text/html,x", ""]'
    assert run_js(["safeUrl"], f"{urls}.map(safeUrl)") == ["https://a.com", "HTTP://a.com", "#", "#", "#"]


def test_browser_csv_neutralises_formulas():
    values = '["=1+1", "+1", "-1", "@x", "  =1", "Developer"]'
    assert run_js(["csvSafe"], f"{values}.map(csvSafe)") == ["'=1+1", "'+1", "'-1", "'@x", "'  =1", "Developer"]


def test_python_exports_neutralise_formulas(tmp_path):
    exporter = DataExporter(output_dir=str(tmp_path))
    jobs = [{"title": "=1+1", "company": "Acme"}]
    assert "'=1+1" in exporter.to_bytes_csv(jobs).decode("utf-8-sig")
    sheet = openpyxl.load_workbook(io.BytesIO(exporter.to_bytes_excel(jobs))).active
    assert sheet["A2"].value == "'=1+1" and sheet["A2"].data_type == "s"
