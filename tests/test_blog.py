import pytest

from flaskr.db import get_db


def test_index(client, auth):
    response = client.get("/")
    assert b"Log In" in response.data
    assert b"Register" in response.data

    auth.login()
    response = client.get("/")
    assert b"test title" in response.data
    assert b"by test on 2018-01-01" in response.data
    assert b"test\nbody" in response.data
    assert b'href="/1/update"' in response.data


@pytest.mark.parametrize(
    ("query", "matches"),
    [(" TITL ", True), ("   ", True), ("body", False), ("%", False)],
)
def test_search_by_title(client, query, matches):
    response = client.get("/", query_string={"q": query})
    assert response.status_code == 200
    assert (b"<h1>test title</h1>" in response.data) == matches
    assert (b"No titles match" in response.data) != matches


def test_pagination_preserves_filters(client, auth, app):
    with app.app_context():
        db = get_db()
        db.executemany(
            "INSERT INTO post (title, body, author_id, created) VALUES (?, ?, ?, ?)",
            [(f"note {num}", "body", 1, "2020-01-01 00:00:00") for num in range(1, 7)],
        )
        db.execute("INSERT INTO favorite SELECT 1, id FROM post WHERE title LIKE 'note %'")
        db.commit()

    home = client.get("/").get_data(as_text=True)
    assert home.count('<article class="post">') == 5
    assert "<h1>note 6</h1>" in home
    assert 'href="/?page=2">下一页' in home
    second = client.get("/?page=2").get_data(as_text=True)
    assert second.count('<article class="post">') == 2
    assert "<h1>note 1</h1>" in second
    assert "<h1>note 6</h1>" not in second
    assert client.get("/?page=bogus").get_data(as_text=True) == home

    auth.login()
    first = client.get("/?view=favorites&q=note").get_data(as_text=True)
    assert "找到 6 篇文章" in first
    assert 'href="/?view=favorites&amp;q=note&amp;page=2">下一页' in first
    filtered = client.get("/?view=favorites&q=note&page=2").get_data(as_text=True)
    assert "找到 6 篇文章" in filtered
    assert '<input type="hidden" name="page" value="2">' in filtered
    assert "<h1>note 1</h1>" in filtered
    assert "<h1>test title</h1>" not in filtered

    removed = client.post(
        "/2/favorite",
        data={"action": "remove", "view": "favorites", "q": "note", "page": "2"},
        follow_redirects=True,
    )
    assert removed.history[0].headers["Location"] == "/?view=favorites&q=note&page=2"
    assert removed.request.args.to_dict() == {"view": "favorites", "q": "note"}
    assert "找到 5 篇文章" in removed.get_data(as_text=True)
    assert removed.data.count(b'<article class="post">') == 5


def test_favorites_for_current_user(client, auth, app):
    with app.app_context():
        db = get_db()
        db.execute(
            "INSERT INTO post (title, body, author_id) VALUES (?, ?, ?)",
            ("second post", "another body", 2),
        )
        db.commit()

    assert client.get("/?view=favorites").headers["Location"] == "/auth/login"
    auth.login()
    home = client.get("/").get_data(as_text=True)
    assert 'href="/?view=favorites">我的收藏</a>' in home
    assert home.count('aria-pressed="false"') == 2
    assert "还没有收藏文章。" in client.get("/?view=favorites").get_data(as_text=True)

    for post_id in (1, 2, 2):
        assert client.post(f"/{post_id}/favorite", data={"action": "add"}).status_code == 302

    home = client.get("/").get_data(as_text=True)
    assert home.count('aria-pressed="true"') == 2
    assert home.count("★") == 2
    assert "已收藏此篇文章。" not in home
    favorites = client.get("/?view=favorites").get_data(as_text=True)
    assert "<h1>test title</h1>" in favorites
    assert "<h1>second post</h1>" in favorites

    search = client.get("/?view=favorites&q=second").get_data(as_text=True)
    assert "<h1>test title</h1>" not in search
    assert "<h1>second post</h1>" in search

    response = client.post(
        "/2/favorite", data={"action": "remove", "view": "favorites", "q": "second"}
    )
    assert response.headers["Location"] == "/?view=favorites&q=second"
    favorites = client.get("/?view=favorites").get_data(as_text=True)
    assert "<h1>test title</h1>" in favorites
    assert "<h1>second post</h1>" not in favorites

    with client.session_transaction() as session:
        session["user_id"] = 2
    assert "还没有收藏文章。" in client.get("/?view=favorites").get_data(as_text=True)


@pytest.mark.parametrize("path", ("/create", "/1/update", "/1/delete", "/1/favorite"))
def test_login_required(client, path):
    response = client.post(path)
    assert response.headers["Location"] == "/auth/login"


def test_author_required(app, client, auth):
    # change the post author to another user
    with app.app_context():
        db = get_db()
        db.execute("UPDATE post SET author_id = 2 WHERE id = 1")
        db.commit()

    auth.login()
    # current user can't modify other user's post
    assert client.post("/1/update").status_code == 403
    assert client.post("/1/delete").status_code == 403
    # current user doesn't see edit link
    assert b'href="/1/update"' not in client.get("/").data


@pytest.mark.parametrize("path", ("/2/update", "/2/delete"))
def test_exists_required(client, auth, path):
    auth.login()
    assert client.post(path).status_code == 404


def test_create(client, auth, app):
    auth.login()
    assert client.get("/create").status_code == 200
    client.post("/create", data={"title": "created", "body": "这是一段测试正文。"})

    with app.app_context():
        db = get_db()
        count = db.execute("SELECT COUNT(id) FROM post").fetchone()[0]
        assert count == 2


def test_update(client, auth, app):
    auth.login()
    assert client.get("/1/update").status_code == 200
    client.post("/1/update", data={"title": "updated", "body": "这是一段测试正文。"})

    with app.app_context():
        db = get_db()
        post = db.execute("SELECT * FROM post WHERE id = 1").fetchone()
        assert post["title"] == "updated"


@pytest.mark.parametrize("path", ("/create", "/1/update"))
def test_create_update_validate(client, auth, path):
    auth.login()
    response = client.post(path, data={"title": "", "body": ""})
    assert b"Title is required." in response.data

#`parametrize` 让同一个测试分别检查新建和编辑，`assert` 检查网页有没有出现预期提示。测试会用临时数据库，你在博客里发的文章不会被改动。
@pytest.mark.parametrize("path", ("/create", "/1/update"))
def test_blank_body_is_rejected(client, auth, path):
    auth.login()
    response = client.post(path, data={"title": "正常标题", "body": "   "})
    assert "正文不能为空" in response.get_data(as_text=True)

def test_delete(client, auth, app):
    auth.login()
    client.post("/1/favorite", data={"action": "add"})
    response = client.post("/1/delete")
    assert response.headers["Location"] == "/"

    with app.app_context():
        db = get_db()
        post = db.execute("SELECT * FROM post WHERE id = 1").fetchone()
        assert post is None
        assert db.execute("SELECT * FROM favorite WHERE post_id = 1").fetchone() is None
