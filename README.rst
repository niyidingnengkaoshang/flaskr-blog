Flaskr
======

此项目是基于Flask官方Flaskr示例的本地博客，可以按标题搜索所有已经发布的文章。
注册输入账户名和密码即可完成注册，在进行登录，然后就可以发文章了。
文章包括标题和内容，标题和正文不能为空。访客可以按标题搜索已发布的文章，登录用户可以修改自己发布的文章。

首次运行时，在 Ubuntu 终端进入项目目录。
init-db 只执行一次，重复执行会清空已有的用户和文章::

    python3 -m venv .venv
    source .venv/bin/activate
    python -m pip install -e ".[test]"
    python -m flask --app flaskr init-db
    python -m pytest -q
    python -m flask --app flaskr run

启动后访问 http://127.0.0.1:5000/ 。

日常启动时，进入项目目录后执行::
    Ubuntu 需要安装 python3-venv，这是创建虚拟环境用的。
    source .venv/bin/activate
    python -m flask --app flaskr run
The basic blog app built in the Flask `tutorial`_.

.. _tutorial: https://flask.palletsprojects.com/tutorial/


Install
-------

**Be sure to use the same version of the code as the version of the docs
you're reading.** You probably want the latest tagged version, but the
default Git version is the main branch. ::

    # clone the repository
    $ git clone https://github.com/pallets/flask
    $ cd flask
    # checkout the correct version
    $ git tag  # shows the tagged versions
    $ git checkout latest-tag-found-above
    $ cd examples/tutorial

Create a virtualenv and activate it::

    $ python3 -m venv .venv
    $ . .venv/bin/activate

Or on Windows cmd::

    $ py -3 -m venv .venv
    $ .venv\Scripts\activate.bat

Install Flaskr::

    $ pip install -e .

Or if you are using the main branch, install Flask from source before
installing Flaskr::

    $ pip install -e ../..
    $ pip install -e .


Run
---

.. code-block:: text

    $ flask --app flaskr init-db #此命令只在第一次执行，重复执行会清空已有的用户和文章。
    $ flask --app flaskr run --debug

Open http://127.0.0.1:5000 in a browser.


Test
----

::

    $ pip install '.[test]'
    $ pytest

Run with coverage report::

    $ coverage run -m pytest
    $ coverage report
    $ coverage html  # open htmlcov/index.html in a browser
