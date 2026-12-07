Flaskr 博客
===========

Flaskr 是一个在本机运行的小型博客。访客可以浏览和搜索文章，登录用户可以发文章、管理自己发布的文章，以及收藏想留着以后看的内容。项目基于 Flask 3.1.3 的官方教程示例，增加了标题搜索、表单校验、个人收藏和分页。 `Flask 官方教程`_

功能
----

* **账号与权限**。注册、登录和退出。登录后可以发布文章，只有作者能编辑或删除自己的文章。
* **文章校验**。新建和编辑时去掉标题及正文首尾的空白，拦截空标题和空正文。
* **标题搜索**。使用 ``q`` 参数匹配标题中的关键词，展示匹配总数，并提供清空搜索的入口。
* **个人收藏**。点击文章旁的星标收藏或取消收藏。导航栏的「我的收藏」只显示当前账号收藏的文章。
* **分页**。文章按发布时间从新到旧排列，每页最多 5 篇。「上一页」和「下一页」会保留搜索词和收藏筛选。

技术栈
------

* **Python 与 Flask** 处理路由、表单、会话和权限。注册时用 Werkzeug 生成密码哈希，登录成功后通过 Flask 会话记住用户 ID。
* **SQLite** 保存数据。``user`` 表保存账号，``post`` 表通过 ``author_id`` 关联作者，``favorite`` 表通过 ``(user_id, post_id)`` 记录收藏。同一个用户收藏同一篇文章只占一条记录。
* **Jinja、HTML 和 CSS** 渲染页面。Flask 将查询结果传给 Jinja，模板生成文章列表、星标和翻页链接，浏览器显示返回的 HTML。
* **pytest** 使用临时 SQLite 数据库验证登录、文章操作、搜索、收藏和分页。

一次翻页请求
------------

1. 在首页点「下一页」，浏览器向 ``/?page=2`` 发起 GET 请求。
2. Flask 的 ``index()`` 从请求参数读取页码、搜索词和收藏筛选，用 ``COUNT(*)`` 计算匹配总数。
3. SQLite 按发布时间和文章 ID 排序。第二页用 ``LIMIT 5 OFFSET 5`` 跳过前 5 篇，最多取 5 篇。
4. Flask 把本页文章、当前页码和总页数传给 Jinja。模板渲染列表，并根据页码显示可用的翻页链接。

项目结构
--------

.. code-block:: text

   flaskr/
     __init__.py          创建 Flask 应用并注册路由
     auth.py              注册、登录、退出和身份检查
     blog.py              文章操作、搜索、收藏和分页
     db.py                管理连接和初始化数据库
     schema.sql           用户表、文章表和重建数据库时的清理语句
     favorite.sql         收藏表的建表语句
     templates/          Jinja 页面模板
     static/style.css    页面样式
   tests/                pytest 测试与测试数据

本地运行
--------

在 Ubuntu 或 WSL 的 Ubuntu 终端运行以下命令。系统需要 Python 3 和 ``venv`` 模块，Ubuntu 缺少该模块时可安装 ``python3-venv``。

第一次运行时才执行 ``init-db``。重复执行会清空已有的用户、文章和收藏。

.. code-block:: bash

   git clone https://github.com/niyidingnengkaoshang/flaskr-blog.git
   cd flaskr-blog
   python3 -m venv .venv
   source .venv/bin/activate
   python -m pip install -e ".[test]"
   python -m flask --app flaskr init-db
   python -m flask --app flaskr run --port 5055

启动后打开 `博客首页`_。日常启动时，进入项目目录，激活虚拟环境，再运行最后一条启动命令即可。

演示流程
--------

1. 点击「Register」注册，然后点「Log In」登录。
2. 点击「New」发布文章。可以试着用空白标题提交一次，再输入完整内容保存。
3. 在首页搜索标题。点击文章旁的空心星，再打开「我的收藏」查看结果。点击实心星可以取消收藏。
4. 当列表有超过 5 篇文章时，滚动到底部点击「下一页」。点左上角的「Flaskr」即可回到全部文章。

运行测试
--------

在项目目录中激活虚拟环境后执行以下命令。

.. code-block:: bash

   python -m pytest -q

.. _Flask 官方教程: https://flask.palletsprojects.com/en/3.1.x/tutorial/
.. _博客首页: http://127.0.0.1:5055/
