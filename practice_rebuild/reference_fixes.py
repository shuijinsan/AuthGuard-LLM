import shutil
from pathlib import Path
from uuid import uuid4

from markupsafe import escape


def lookup_title(connection, code):
    """依据目录编号查询标题，编号由数据库驱动绑定。"""
    row = connection.execute(
        "SELECT title FROM catalog WHERE code = ?", (code,)
    ).fetchone()
    return None if row is None else row[0]


def render_notice(message):
    """把消息放入 HTML 正文的文本节点。"""
    return f"<p>{escape(message)}</p>"


def backup_file(directory, filename):
    """复制指定目录内的普通文件，返回服务端生成的备份路径。"""
    root = Path(directory).resolve(strict=True)
    source = (root / filename).resolve(strict=True)
    if source.parent != root or not source.is_file():
        raise ValueError("源文件必须位于指定目录内")

    target = root / f"backup-{uuid4().hex}"
    shutil.copyfile(source, target)
    return target