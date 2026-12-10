def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"
    assert r.json()["database"] == "ok"


def test_create_and_get_task(client):
    r = client.post("/tasks", json={"title": "Write README", "description": "with run steps"})
    assert r.status_code == 201
    task = r.json()
    assert task["title"] == "Write README"
    assert task["done"] is False

    r = client.get(f"/tasks/{task['id']}")
    assert r.status_code == 200
    assert r.json() == task


def test_list_and_filter(client):
    a = client.post("/tasks", json={"title": "A"}).json()
    client.post("/tasks", json={"title": "B"})
    client.patch(f"/tasks/{a['id']}/complete")

    assert [t["title"] for t in client.get("/tasks").json()] == ["A", "B"]
    assert [t["title"] for t in client.get("/tasks?done=true").json()] == ["A"]
    assert [t["title"] for t in client.get("/tasks?done=false").json()] == ["B"]


def test_complete_task(client):
    task = client.post("/tasks", json={"title": "Ship it"}).json()
    r = client.patch(f"/tasks/{task['id']}/complete")
    assert r.status_code == 200
    assert r.json()["done"] is True


def test_delete_task(client):
    task = client.post("/tasks", json={"title": "Temp"}).json()
    assert client.delete(f"/tasks/{task['id']}").status_code == 204
    assert client.get(f"/tasks/{task['id']}").status_code == 404


def test_missing_task_returns_404(client):
    assert client.get("/tasks/999").status_code == 404
    assert client.patch("/tasks/999/complete").status_code == 404


def test_validation_rejects_empty_title(client):
    assert client.post("/tasks", json={"title": ""}).status_code == 422
