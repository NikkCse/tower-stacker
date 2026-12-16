from app import app

client = app.test_client()


def test_health_returns_ok():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.get_json()["status"] == "ok"


def test_info_has_expected_fields():
    data = client.get("/api/info").get_json()
    for field in ["task_id", "az", "version", "difficulty"]:
        assert field in data


def test_difficulty_is_in_safe_range():
    assert 0.5 <= client.get("/api/info").get_json()["difficulty"] <= 3.0


def test_home_page_has_the_game():
    res = client.get("/")
    assert res.status_code == 200
    assert b"Tower" in res.data
