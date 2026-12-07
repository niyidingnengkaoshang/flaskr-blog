from flask import Blueprint
from flask import flash
from flask import g
from flask import redirect
from flask import render_template
from flask import request
from flask import url_for
from werkzeug.exceptions import abort

from .auth import login_required
from .db import get_db

bp = Blueprint("blog", __name__)
POSTS_PER_PAGE = 5


@bp.route("/")
def index():
    """Show a page of recent posts, with optional title and favorites filters."""
    query = request.args.get("q", "").strip()
    view = "favorites" if request.args.get("view") == "favorites" else None
    if view and not g.user:
        return redirect(url_for("auth.login"))

    from_where = (
        " FROM post p JOIN user u ON p.author_id = u.id"
        " LEFT JOIN favorite f ON f.post_id = p.id AND f.user_id = ?"
    )
    parameters = [g.user["id"] if g.user else None]
    filters = []

    if query:
        filters.append("instr(lower(p.title), lower(?)) > 0")
        parameters.append(query)
    if view:
        filters.append("f.post_id IS NOT NULL")
    if filters:
        from_where += " WHERE " + " AND ".join(filters)

    page = max(1, request.args.get("page", default=1, type=int))
    db = get_db()
    with db:
        db.execute("BEGIN")
        total_posts = db.execute("SELECT COUNT(*)" + from_where, parameters).fetchone()[0]
        total_pages = max(1, (total_posts + POSTS_PER_PAGE - 1) // POSTS_PER_PAGE)
        if page > total_pages:
            return redirect(
                url_for(
                    "blog.index", view=view, q=query or None,
                    page=total_pages if total_pages > 1 else None,
                )
            )
        offset = (page - 1) * POSTS_PER_PAGE
        posts = db.execute(
            "SELECT p.id, title, body, created, author_id, username,"
            " f.post_id IS NOT NULL AS is_favorite"
            + from_where
            + " ORDER BY p.created DESC, p.id DESC LIMIT ? OFFSET ?",
            (*parameters, POSTS_PER_PAGE, offset),
        ).fetchall()
    return render_template(
        "blog/index.html",
        posts=posts,
        query=query,
        view=view,
        page=page,
        total_posts=total_posts,
        total_pages=total_pages,
    )


def get_post(id, check_author=True):
    """Get a post and its author by id.

    Checks that the id exists and optionally that the current user is
    the author.

    :param id: id of post to get
    :param check_author: require the current user to be the author
    :return: the post with author information
    :raise 404: if a post with the given id doesn't exist
    :raise 403: if the current user isn't the author
    """
    post = (
        get_db()
        .execute(
            "SELECT p.id, title, body, created, author_id, username"
            " FROM post p JOIN user u ON p.author_id = u.id"
            " WHERE p.id = ?",
            (id,),
        )
        .fetchone()
    )

    if post is None:
        abort(404, f"Post id {id} doesn't exist.")

    if check_author and post["author_id"] != g.user["id"]:
        abort(403)

    return post


@bp.route("/create", methods=("GET", "POST"))
@login_required
def create():
    """Create a new post for the current user."""
    if request.method == "POST":
        title = request.form["title"].strip()#.strip() 会去掉首尾空格
        body = request.form["body"].strip()
        error = None

        if not title:
            error = "Title is required."
        elif not body:
            error = "正文不能为空。"

        if error is not None:
            flash(error)
        else:
            db = get_db()
            db.execute(
                "INSERT INTO post (title, body, author_id) VALUES (?, ?, ?)",
                (title, body, g.user["id"]),
            )
            db.commit()
            return redirect(url_for("blog.index"))

    return render_template("blog/create.html")


@bp.route("/<int:id>/update", methods=("GET", "POST"))
@login_required
def update(id):
    """Update a post if the current user is the author."""
    post = get_post(id)

    if request.method == "POST":
        title = request.form["title"].strip()#.strip() 会去掉首尾空格
        body = request.form["body"].strip()
        error = None

        if not title:
            error = "Title is required.需要写入标题才可以进行下一步。"
        elif not body:
            error = "正文不能为空。"

        if error is not None:
            flash(error)
        else:
            db = get_db()
            db.execute(
                "UPDATE post SET title = ?, body = ? WHERE id = ?", (title, body, id)
            )
            db.commit()
            return redirect(url_for("blog.index"))

    return render_template("blog/update.html", post=post)


@bp.route("/<int:id>/delete", methods=("POST",))
@login_required
def delete(id):
    """Delete a post.

    Ensures that the post exists and that the logged in user is the
    author of the post.
    """
    get_post(id)
    db = get_db()
    db.execute("DELETE FROM favorite WHERE post_id = ?", (id,))
    db.execute("DELETE FROM post WHERE id = ?", (id,))
    db.commit()
    return redirect(url_for("blog.index"))

@bp.post("/<int:id>/favorite")
@login_required
def favorite(id):
    get_post(id, check_author=False)
    db = get_db()
    if request.form.get("action") == "remove":## 说明用户点击了取消收藏按钮
        db.execute(
            "DELETE FROM favorite WHERE user_id = ? AND post_id = ?",#就从数据库中删掉此记录
            (g.user["id"], id),
        )
    else:# 说明用户点击了收藏按钮
        db.execute(
            "INSERT INTO favorite (user_id, post_id)"#数据库中插入用户几收藏了那篇文章
            " SELECT ?, id FROM post WHERE id = ?"
            " ON CONFLICT (user_id, post_id) DO NOTHING",
            (g.user["id"], id),
        )
    db.commit()#保存此次刷新
    view = "favorites" if request.form.get("view") == "favorites" else None
    query = request.form.get("q") or None
    page = request.form.get("page", default=1, type=int)
    return redirect(
        url_for("blog.index", view=view, q=query, page=page if page > 1 else None)
    )
