"""Admin API test on a temporary database."""
import os, tempfile
os.environ.update(DATABASE_URL="sqlite:///" + tempfile.mktemp(suffix=".db"), ADMIN_EMAIL="admin@example.com", ADMIN_PASSWORD="adminpass123")
import asyncio, json
import main

def call(method, path, body=None, token=None):
    """Send one request straight to the ASGI app, so no extra test package is needed."""
    headers = [(b"content-type", b"application/json")] + ([(b"authorization", b"Bearer " + token.encode())] if token else [])
    scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": method, "path": path, "raw_path": path.encode(),
             "query_string": b"", "headers": headers, "scheme": "http", "server": ("test", 80), "client": ("test", 1), "root_path": ""}
    sent = []
    async def receive(): return {"type": "http.request", "body": json.dumps(body).encode() if body else b""}
    async def send(message): sent.append(message)
    asyncio.run(main.app(scope, receive, send))
    data = b"".join(m.get("body", b"") for m in sent[1:])
    return sent[0]["status"], json.loads(data or "null")

if __name__ == "__main__":
    def register(name):
        return call("POST", "/api/auth/register", {"name": name, "email": f"{name}@example.com", "password": "password123"})[1]["access_token"]
    supplier, buyer = register("supplier"), register("buyer")
    w = call("POST", "/api/waste", {"material_type": "NBR scrap", "quantity_kg": 100, "quality_percent": 85}, supplier)[1]
    r = call("POST", "/api/requirements", {"material_type": "NBR scrap", "quantity_kg": 50, "min_quality_percent": 70}, buyer)[1]
    ex = call("POST", "/api/exchanges", {"waste_id": w["id"], "requirement_id": r["id"], "quantity_kg": 50}, buyer)[1]
    assert call("GET", "/api/admin/overview", token=supplier)[0] == 401
    assert call("POST", "/api/admin/login", {"email": "admin@example.com", "password": "wrongpass1"})[0] == 401
    admin = call("POST", "/api/admin/login", {"email": "admin@example.com", "password": "adminpass123"})[1]["access_token"]
    assert call("GET", "/api/waste", token=admin)[0] == 401
    print("ok admin and company logins are separate")
    data = call("GET", "/api/admin/overview", token=admin)[1]
    assert data["stats"]["users"] == 2 and data["stats"]["exchanges"] == 1
    assert call("POST", f"/api/admin/exchanges/{ex['id']}/cancel", token=admin)[0] == 200
    assert call("POST", f"/api/admin/exchanges/{ex['id']}/cancel", token=admin)[0] == 400
    assert call("GET", "/api/exchanges", token=buyer)[1][0]["status"] == "Cancelled"
    print("ok exchange management")
    uid = next(u["id"] for u in data["users"] if u["name"] == "buyer")
    assert call("PATCH", f"/api/admin/users/{uid}", {"is_active": False}, admin)[0] == 200
    assert call("GET", "/api/waste", token=buyer)[0] == 401
    assert any(l["action"] == "User deactivated" for l in call("GET", "/api/admin/overview", token=admin)[1]["logs"])
    print("ok user management and activity log")
