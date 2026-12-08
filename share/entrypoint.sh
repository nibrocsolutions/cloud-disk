#!/bin/bash
# Share only Uploads over SMB so an iPhone can copy a large batch straight onto the drive.
set -euo pipefail

if [ -z "${SMB_PASSWORD:-}" ]; then
  echo "Set SMB_PASSWORD in .env before starting the share. Uploads stays off until then." >&2
  exit 1
fi
case "$SMB_PASSWORD" in
  *$'\n'*)
    echo "SMB_PASSWORD cannot contain a line break." >&2
    exit 1
    ;;
esac
if [ "${#SMB_PASSWORD}" -lt 8 ]; then
  echo "SMB_PASSWORD needs at least 8 characters." >&2
  exit 1
fi

/render.sh /etc/samba/smb.conf

if ! id -u appuser >/dev/null 2>&1; then
  useradd --system --uid 10001 --no-create-home --shell /usr/sbin/nologin appuser
fi
if ! id -u "${SMB_USER:-cloud}" >/dev/null 2>&1; then
  useradd --system --no-create-home --shell /usr/sbin/nologin "${SMB_USER:-cloud}"
fi

mkdir -p /disk/Uploads
chown 10001:10001 /disk/Uploads 2>/dev/null || true

printf '%s\n%s\n' "$SMB_PASSWORD" "$SMB_PASSWORD" | smbpasswd -a -s "${SMB_USER:-cloud}"
exec smbd --foreground --no-process-group --debug-stdout
