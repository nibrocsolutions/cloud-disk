"""Start the page and the share watcher. The page runs as uid 10001."""

import os
import shlex
import shutil
import signal
import subprocess
import sys


def main() -> None:
    port = os.environ.get("PORT", "8050")
    watch = subprocess.Popen([sys.executable, "-m", "app.share_watch"])
    account = "appuser"
    runner = shutil.which("runuser")
    command = [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", port]
    if runner:
        command = [runner, "-u", account, "--", *command]
    else:
        command = ["su", "-s", "/bin/sh", account, "-c", " ".join(shlex.quote(part) for part in command)]
    page = subprocess.Popen(command)

    def stop(_signum, _frame) -> None:
        page.terminate()
        watch.terminate()
        subprocess.run(["smbcontrol", "smbd", "shutdown"], check=False, capture_output=True)

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    code = page.wait()
    watch.terminate()
    subprocess.run(["smbcontrol", "smbd", "shutdown"], check=False, capture_output=True)
    try:
        watch.wait(timeout=5)
    except subprocess.TimeoutExpired:
        watch.kill()
    raise SystemExit(code)


if __name__ == "__main__":
    main()
