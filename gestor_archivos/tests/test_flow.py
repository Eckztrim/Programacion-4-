import io
import time

from conftest import make_user


def upload(client, h, name="notas.txt", content=b"hola\nmundo\n", **form):
    return client.post("/api/v1/files", headers=h, content_type="multipart/form-data",
                       data={"file": (io.BytesIO(content), name), **form})


def wait_processed(client, h, fid):
    for _ in range(50):
        d = client.get(f"/api/v1/files/{fid}", headers=h).get_json()
        if d["scan_status"] != "pending":
            return d
        time.sleep(0.1)
    raise AssertionError("el procesamiento en segundo plano no terminó")


def test_auth_required_and_validation(client):
    assert client.get("/api/v1/files").status_code == 401
    r = client.post("/api/v1/auth/register", json={"username": "a", "password": "x"})
    assert r.status_code == 400 and "details" in r.get_json()


def test_full_lifecycle(client):
    h = make_user(client, "eckz")
    folder = client.post("/api/v1/folders", headers=h, json={"name": "docs"}).get_json()

    r = upload(client, h, folder_id=folder["id"])
    assert r.status_code == 201
    fid = r.get_json()["id"]

    d = wait_processed(client, h, fid)           # asyncio: hash + metadatos + escaneo
    assert d["scan_status"] == "skipped" and len(d["sha256"]) == 64
    assert d["meta"]["extra"]["lines"] == 2      # metadatos en Mongo

    listing = client.get(f"/api/v1/files?folder_id={folder['id']}", headers=h).get_json()
    assert listing["files"][0]["scan_status"] == "skipped"   # la caché se invalidó

    dl = client.get(f"/api/v1/files/{fid}/download", headers=h)
    assert dl.data == b"hola\nmundo\n" and "attachment" in dl.headers["Content-Disposition"]

    assert client.put(f"/api/v1/files/{fid}", headers=h, json={"name": "nuevo.txt", "folder_id": None}).get_json()["original_name"] == "nuevo.txt"

    assert client.delete(f"/api/v1/files/{fid}", headers=h).status_code == 204
    assert client.get(f"/api/v1/files/{fid}", headers=h).status_code == 404
    assert len(client.get("/api/v1/trash", headers=h).get_json()) == 1
    assert client.post(f"/api/v1/files/{fid}/restore", headers=h).status_code == 204
    assert client.delete(f"/api/v1/files/{fid}/purge", headers=h).status_code == 409   # no está en papelera
    client.delete(f"/api/v1/files/{fid}", headers=h)
    assert client.delete(f"/api/v1/files/{fid}/purge", headers=h).status_code == 204

    actions = [e["action"] for e in client.get("/api/v1/audit", headers=h).get_json()]
    assert {"upload", "download", "trash", "purge", "processed"} <= set(actions)


def test_isolation_and_sharing(client):
    a, b = make_user(client, "alice"), make_user(client, "bob")
    fid = upload(client, a).get_json()["id"]

    assert client.get(f"/api/v1/files/{fid}", headers=b).status_code == 404         # sin permiso
    assert client.delete(f"/api/v1/files/{fid}", headers=b).status_code == 404

    assert client.post(f"/api/v1/files/{fid}/share", headers=a, json={"username": "bob"}).status_code == 204
    assert client.get(f"/api/v1/files/{fid}/download", headers=b).status_code == 200  # lectura sí
    assert client.delete(f"/api/v1/files/{fid}", headers=b).status_code == 404         # escritura no
    assert client.get("/api/v1/shared", headers=b).get_json()[0]["id"] == fid

    link = client.post(f"/api/v1/files/{fid}/share-link", headers=a, json={"ttl_seconds": 60}).get_json()
    assert client.get("/s/" + link["url"].rsplit("/", 1)[1]).status_code == 200       # público
    assert client.get("/s/token-falso").status_code == 404


def test_upload_rules(client):
    h = make_user(client, "eckz")
    assert upload(client, h, name="virus.exe").status_code == 415
    r = upload(client, h, name="../../etc/passwd.txt")                  # path traversal
    assert r.get_json()["original_name"] == "etc_passwd.txt"
    for _ in range(4):
        assert upload(client, h).status_code == 201
    assert upload(client, h).status_code == 429                          # 6.ª subida > límite de 5


def test_logout_revokes_token(client):
    h = make_user(client, "eckz")
    assert client.get("/api/v1/files", headers=h).status_code == 200
    assert client.post("/api/v1/auth/logout", headers=h).status_code == 204
    assert client.get("/api/v1/files", headers=h).status_code == 401


def test_web_flow(client):
    assert client.get("/app").status_code == 302                         # redirige a login
    client.post("/register", data={"username": "eckz", "password": "password123"})
    assert client.post("/login", data={"username": "eckz", "password": "password123"}).status_code == 302
    client.post("/app/upload", content_type="multipart/form-data", data={"file": (io.BytesIO(b"x"), "a.txt")})
    page = client.get("/app").get_data(as_text=True)
    assert "a.txt" in page
    client.get("/logout")
    assert client.get("/app").status_code == 302
