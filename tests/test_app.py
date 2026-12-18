from app import app

client = app.test_client()


def test_health():
    assert client.get("/health").get_json() == {"status": "ok"}


def test_task_life_cycle():
    created = client.post("/tasks", json={"title": "learn docker"})
    assert created.status_code == 201
    url = f"/tasks/{created.get_json()['id']}"

    assert client.get(url).get_json()["title"] == "learn docker"
    assert client.put(url).get_json()["done"] is True
    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404


def test_bad_input_is_rejected():
    for body in [{}, {"title": ""}, {"title": 5}, ["not", "an", "object"]]:
        assert client.post("/tasks", json=body).status_code == 400


def test_metrics_are_exposed():
    client.get("/tasks")
    assert b"http_requests_total" in client.get("/metrics").data
