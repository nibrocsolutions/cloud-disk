"""Turn the Uploads share on or off when Admin changes it.

The page keeps running. This loop is the only thing that starts or stops
the share.
"""

import logging
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

from app.config import settings
from app.runtime import share_config, write_share_status

logger = logging.getLogger("cloud_disk.share")
_process: subprocess.Popen | None = None


def render_script() -> Path:
    bundled = Path("/opt/cloud-disk/render.sh")
    local = Path(__file__).resolve().parents[1] / "share" / "render.sh"
    if bundled.is_file():
        return bundled
    return local


def _run(command: list[str], **kwargs) -> subprocess.CompletedProcess:
    return subprocess.run(command, check=True, text=True, **kwargs)


def stop_share() -> None:
    global _process
    if shutil.which("smbcontrol"):
        subprocess.run(["smbcontrol", "smbd", "shutdown"], check=False, capture_output=True)
    if _process is not None:
        _process.terminate()
        try:
            _process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            _process.kill()
        _process = None


def apply_share() -> None:
    global _process
    config = share_config()
    if not config["enabled"]:
        stop_share()
        write_share_status(False, "The share is off.")
        return
    if not shutil.which("smbd") or not shutil.which("smbpasswd"):
        write_share_status(False, "This copy of the app cannot open the share.")
        return
    script = render_script()
    folder = Path(settings.disk_root).resolve() / "Uploads"
    env = os.environ.copy()
    env["SMB_USER"] = config["user"]
    env["SMB_GRACE_SECONDS"] = str(config["grace"])
    env["SMB_PATH"] = str(folder)
    _run(["bash", str(script), "/etc/samba/smb.conf"], env=env, capture_output=True)
    if shutil.which("id") and subprocess.run(["id", "appuser"], capture_output=True).returncode != 0:
        _run(["useradd", "--system", "--uid", "10001", "--no-create-home", "--shell", "/usr/sbin/nologin", "appuser"])
    if subprocess.run(["id", config["user"]], capture_output=True).returncode != 0:
        _run(["useradd", "--system", "--no-create-home", "--shell", "/usr/sbin/nologin", config["user"]])
    folder.mkdir(parents=True, exist_ok=True)
    subprocess.run(["chown", "10001:10001", str(folder)], check=False)
    _run(
        ["smbpasswd", "-a", "-s", config["user"]],
        input=f"{config['password']}\n{config['password']}\n",
        capture_output=True,
    )
    stop_share()
    _process = subprocess.Popen(
        ["smbd", "--foreground", "--no-process-group", "--debug-stdout"],
        start_new_session=True,
    )
    time.sleep(0.4)
    if _process.poll() is not None:
        write_share_status(False, "The share did not start.")
        return
    write_share_status(
        True,
        f"The share is on. In Files, connect to smb:// this Pi and sign in as {config['user']}. Open Uploads.",
    )


def watch(stop_flag: list[bool] | None = None) -> None:
    last = None
    while not (stop_flag and stop_flag[0]):
        try:
            current = share_config()
            marker = (current["enabled"], current["user"], current["password"], current["grace"], current["generation"])
            if marker != last:
                try:
                    apply_share()
                except subprocess.CalledProcessError:
                    logger.warning("The share was not changed")
                    write_share_status(False, "The share was not changed. Check the sign-in and try again.")
                except Exception:
                    logger.exception("The share was not changed")
                    write_share_status(False, "The share was not changed. Check the sign-in and try again.")
                last = marker
        except Exception:
            logger.exception("The share settings could not be read")
        for _ in range(10):
            if stop_flag and stop_flag[0]:
                break
            time.sleep(0.1)
    stop_share()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
    stop_flag = [False]

    def request_stop(_signum, _frame) -> None:
        stop_flag[0] = True

    signal.signal(signal.SIGTERM, request_stop)
    signal.signal(signal.SIGINT, request_stop)
    watch(stop_flag)


if __name__ == "__main__":
    main()
    sys.exit(0)
