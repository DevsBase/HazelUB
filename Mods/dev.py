from Hazel.enums import USABLE, WORKS
import asyncio
import filecmp
import fnmatch
import io
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

from pyrogram import filters
from pyrogram.client import Client
from pyrogram.types import Message, InlineQuery

import restart
from Hazel import Tele
from Hazel.utils import aexec

try:
    from config import REPO_LINK
except ImportError:
    REPO_LINK = "https://github.com/DevsBase/HazelUB"


@Tele.on_message(filters.command(["e", "eval"]), sudo=True)
@Tele.on_inline_query(filters.regex(r"^(e|eval)\s"), sudo=True)
async def evalFunc(c: Client, m: Message | InlineQuery):
    if not m or not m.from_user:
        return
    
    if Tele.getClientPrivilege(user_id=m.from_user.id) != "sudo":
        return await Tele.message(m).reply(
            "This client don't have `sudo` privillage. It is required to use this command."
        )

    cmd = m.text.split(None, 1) if isinstance(m, Message) else( # type: ignore
        m.query.split(None, 1)
    ) 

    client = Tele.getClientById(m.from_user.id) or Tele.bot

    if len(cmd) == 1:
        return await Tele.message(m).reply("No code provided.")
    if isinstance(m, Message):
        s = await m.reply("Evaluating...")
    try:
        result = await aexec(cmd[1], c, m)
    except Exception as e:
        result = (str(e), None)

    if len(result[0]) > 1999 or (result[1] and len(str(result[1])) > 1999):

        with open("eval.txt", "w", encoding="utf-8") as f:
            f.write(f"Output:\n{result[0]}\n\nResult:\n{result[1]}")

        if isinstance(m, Message):
            await m.reply_document(document="eval.txt")
            try:
                await Tele.message(s).delete()
            except: ...
        else:
            await Tele.inline(m).answer_text(title="Eval Result", text=f"You will rcv the result in @{client.me.username}.") # type: ignore
            await client.send_document(
                chat_id=m.from_user.id, document="eval.txt", caption="Eval Result"
            )
        await asyncio.to_thread(os.remove, "eval.txt")

    elif not result[1]:
        if isinstance(m, InlineQuery):
            return await Tele.inline(m).answer_text("Eval Result", f"Output:```python\n{result[0]}```")
        await Tele.message(s).edit(f"Output:```python\n{result[0]}```", business_connection_id=m.business_connection_id)
    elif not result[0]:
        if isinstance(m, InlineQuery):
            return await Tele.inline(m).answer_text("Eval Result", f"Result:```python\n{result[1]}```")
        await Tele.message(s).edit(f"Result:```python\n{result[1]}```", business_connection_id=m.business_connection_id)
    else:
        if isinstance(m, InlineQuery):
            return await Tele.inline(m).answer_text("Eval Result", f"Output:```python\n{result[0]}```\nResult:```python\n{result[1]}```")
        await Tele.message(s).edit(
            f"Output:```python\n{result[0]}```\nResult:```python\n{result[1]}```", business_connection_id=m.business_connection_id
        )


@Tele.on_message(filters.command("stop"), sudo=True)
@Tele.on_inline_query(filters.regex(r"^stop"), sudo=True)
async def stopFunc(c: Client, m: Message | InlineQuery):
    if not m or not m.from_user:
        return
    if Tele.getClientPrivilege(user_id=m.from_user.id) != "sudo":
        return await Tele.message(m).reply(
            "This client don't have `sudo` privillage. It is required to use this command."
        )
    await Tele.message(m).reply("Stopping HazelUB...")
    import os

    os._exit(0)


@Tele.on_message(filters.command("restart"), sudo=True)
@Tele.on_inline_query(filters.regex(r"^restart"), sudo=True)
async def restartFunc(c: Client, m: Message | InlineQuery):
    if not m or not m.from_user:
        return
    if Tele.getClientPrivilege(user_id=m.from_user.id) != "sudo":
        return await Tele.message(m).reply(
            "This client don't have `sudo` privillage. It is required to use this command."
        )
    await Tele.message(m).reply("Restarting...")
    restart.restart()


UPDATE_BRANCH = "main"
UPDATE_TIMEOUT = 120
# Files (relative to the project root) that must never be overwritten.
UPDATE_PRESERVE_FILES = {"config.py", ".env", "log.txt"}
# File name patterns that must never be overwritten (session/database files).
UPDATE_PRESERVE_PATTERNS = ("*.session", "*.session-journal", "*.db", "*.sqlite3")
# Directories that are never copied from the archive.
UPDATE_SKIP_DIRS = {".git", "__pycache__", ".venv", "venv"}


def _download_repo_archive() -> bytes:
    base = str(REPO_LINK).rstrip("/")
    url = f"{base}/archive/refs/heads/{UPDATE_BRANCH}.zip"
    req = urllib.request.Request(url, headers={"User-Agent": "HazelUB-Updater"})
    with urllib.request.urlopen(req, timeout=UPDATE_TIMEOUT) as resp:
        return resp.read()


def _apply_repo_archive(data: bytes, root: Path) -> tuple[list[str], bool]:
    """
    Extract the archive and copy every changed file into `root`.
    Returns the list of changed relative paths and whether requirements.txt changed.
    """
    changed: list[str] = []
    with tempfile.TemporaryDirectory() as tmp:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            zf.extractall(tmp)  # zipfile strips absolute paths and ".." components

        top_dirs = [p for p in Path(tmp).iterdir() if p.is_dir()]
        if len(top_dirs) != 1:
            raise RuntimeError("Unexpected archive layout from repository.")
        src_root = top_dirs[0]

        for src in src_root.rglob("*"):
            if not src.is_file():
                continue
            rel = src.relative_to(src_root)
            rel_posix = rel.as_posix()

            if any(part in UPDATE_SKIP_DIRS for part in rel.parts):
                continue
            if rel_posix in UPDATE_PRESERVE_FILES:
                continue
            if any(fnmatch.fnmatch(rel.name, pat) for pat in UPDATE_PRESERVE_PATTERNS):
                continue

            dest = root / rel
            if dest.is_file() and filecmp.cmp(src, dest, shallow=False):
                continue

            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest)
            changed.append(rel_posix)

    return changed, "requirements.txt" in changed


def _install_requirements(root: Path) -> str:
    """Install requirements after an update. Returns an error message, or '' on success."""
    proc = subprocess.run(
        [sys.executable, "-m", "pip", "install", "-q", "-r", str(root / "requirements.txt")],
        capture_output=True,
        text=True,
    )
    return "" if proc.returncode == 0 else proc.stderr[-800:]


@Tele.on_message(filters.command("update"), sudo=True)
@Tele.on_inline_query(filters.regex(r"^update"), sudo=True)
async def updateFunc(c: Client, m: Message | InlineQuery):
    if not m or not m.from_user:
        return
    if Tele.getClientPrivilege(user_id=m.from_user.id) != "sudo":
        return await Tele.message(m).reply(
            "This client don't have `sudo` privillage. It is required to use this command."
        )

    s = await m.reply("Updating HazelUB...") if isinstance(m, Message) else None

    async def send(text: str):
        if isinstance(m, Message) and s:
            return await Tele.message(s).edit(text, business_connection_id=m.business_connection_id)
        if isinstance(m, InlineQuery):
            return await Tele.inline(m).answer_text("HazelUB Update", text)
        return await Tele.message(m).reply(text)

    root = Path.cwd()

    try:
        data = await asyncio.to_thread(_download_repo_archive)
        changed, requirements_changed = await asyncio.to_thread(_apply_repo_archive, data, root)
    except Exception as e:
        return await send(f"Update Failed:```bash\n{e}```")

    if not changed:
        return await send("Already up to date.")

    notes = ""
    if requirements_changed:
        error = await asyncio.to_thread(_install_requirements, root)
        if error:
            notes = f"\n**Dependency install failed:**```bash\n{error}```"

    preview = ", ".join(changed[:10]) + (" ..." if len(changed) > 10 else "")
    await send(
        f"**Update Successful:** {len(changed)} file(s) updated.\n"
        f"`{preview}`{notes}\n\n"
        "`Restarting HazelUB...`"
    )
    restart.restart()


@Tele.on_message(filters.command(["logs", "log", "flogs"]), sudo=True)
async def logsFunc(c: Client, m: Message):
    if not m or not m.from_user:
        return
    if Tele.getClientPrivilege(user_id=m.from_user.id) != "sudo":
        return await m.reply(
            "This client don't have `sudo` privillage. It is required to use this command."
        )

    log_file = Path("log.txt")
    if not log_file.exists():
        return await m.reply("No logs found.")
    with open(log_file, "r") as f:
        log_data = f.read()
    if not "f" in m.command[0]:  # type: ignore
        logs = log_data[-4000:]
        await m.reply(f"Logs:```log\n{logs}```")
    else:
        await m.reply_document(document="log.txt")


@Tele.on_message(filters.command("sh"), sudo=True)
async def shellFunc(c: Client, m: Message):
    if not m or not m.from_user:
        return
    if Tele.getClientPrivilege(user_id=m.from_user.id) != "sudo":
        return await m.reply(
            "This client don't have `sudo` privillage. It is required to use this command."
        )

    cmd = m.text.split(None, 1)  # type: ignore
    if len(cmd) == 1:
        return await m.reply("No command provided.")

    import subprocess

    s = await m.reply("Executing...")
    result = await asyncio.to_thread(
        subprocess.run, cmd[1], shell=True, capture_output=True, text=True
    ) 

    if (
        result.stderr
        and len(result.stderr) > 1999
        or result.stdout
        and len(result.stdout) > 1999
    ):

        with open("shell.txt", "w", encoding="utf-8") as f:
            txt = result.stdout if result.returncode == 0 else result.stderr
            f.write(txt)

        await m.reply_document("shell.txt")
        return os.remove("shell.txt")

    if result.returncode != 0:
        return await Tele.message(s).edit(f"Command Failed:```bash\n{result.stderr}```", business_connection_id=m.business_connection_id)
    await Tele.message(s).edit(f"Command Output:```bash\n{result.stdout}```", business_connection_id=m.business_connection_id)


help = """**Usage:**
> .eval (code) - Evaluate python code.
> .sh (cmd) - Execute shell command.
> .restart - Restart HazelUB.
> .update - Update HazelUB.
> .logs - Get logs.
> .stop - Stop HazelUB.
"""
MOD_CONFIG = {
    "name": "Dev",
    "help": help,
    "works": WORKS.ALL,
    "usable": USABLE.OWNER & USABLE.SUDO
}
