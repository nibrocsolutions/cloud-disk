import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RENDER = ROOT / "share" / "render.sh"


def _render(tmp_path, **env):
    out = tmp_path / "smb.conf"
    run_env = os.environ.copy()
    run_env.update(env)
    result = subprocess.run(
        ["bash", str(RENDER), str(out)],
        capture_output=True,
        text=True,
        env=run_env,
        check=False,
    )
    return result, out


def test_share_config_exposes_only_uploads(tmp_path):
    result, out = _render(tmp_path, SMB_USER="cloud", SMB_GRACE_SECONDS="7200")
    assert result.returncode == 0, result.stderr
    text = out.read_text(encoding="utf-8")
    assert "path = /disk/Uploads" in text
    assert "\n   path = /disk\n" not in text
    assert "guest ok = no" in text
    assert "valid users = cloud" in text
    assert "force user = appuser" in text
    assert "fruit" in text
    assert "streams_xattr" in text
    assert "worm:grace_period = 7200" in text
    assert "*.cloud-disk-part" in text
    assert "follow symlinks = no" in text


def test_share_config_rejects_a_tricky_user_name(tmp_path):
    result, out = _render(tmp_path, SMB_USER="cloud; guest ok = yes", SMB_GRACE_SECONDS="7200")
    assert result.returncode != 0
    assert not out.exists()


def test_share_config_rejects_a_short_grace(tmp_path):
    result, _out = _render(tmp_path, SMB_USER="cloud", SMB_GRACE_SECONDS="30")
    assert result.returncode != 0
    assert "SMB_GRACE_SECONDS" in result.stderr


def test_compose_publishes_the_share_with_the_page():
    text = (ROOT / "docker-compose.yml").read_text(encoding="utf-8")
    assert '"445:445"' in text
    assert "SMB_PASSWORD" not in text
    assert "profiles:" not in text
