#!/bin/bash
# Write the Uploads-only share config. The password never goes in this file.
set -euo pipefail

user_name="${SMB_USER:-cloud}"
grace="${SMB_GRACE_SECONDS:-7200}"
share_path="${SMB_PATH:-/disk/Uploads}"
out="${1:-/etc/samba/smb.conf}"

if ! [[ "$user_name" =~ ^[A-Za-z][A-Za-z0-9._-]{0,31}$ ]]; then
  echo "SMB_USER must be a plain name such as cloud." >&2
  exit 1
fi
if ! [[ "$grace" =~ ^[0-9]+$ ]] || [ "$grace" -lt 60 ]; then
  echo "SMB_GRACE_SECONDS must be at least 60." >&2
  exit 1
fi
if ! [[ "$share_path" =~ ^/[A-Za-z0-9._/-]+$ ]]; then
  echo "SMB_PATH must be a folder on this machine." >&2
  exit 1
fi

mkdir -p "$(dirname "$out")"
cat > "$out" <<EOF
[global]
   workgroup = WORKGROUP
   server string = Cloud Disk
   server role = standalone server
   security = user
   map to guest = never
   min protocol = SMB2
   unix charset = UTF-8
   load printers = no
   printing = bsd
   printcap name = /dev/null
   disable spoolss = yes
   ea support = yes
   vfs objects = catia fruit streams_xattr
   fruit:metadata = stream
   fruit:model = MacSamba
   fruit:nfs_aces = no
   fruit:posix_rename = yes
   fruit:veto_appledouble = yes
   fruit:wipe_intentionally_left_blank_rfork = yes
   fruit:delete_empty_adfiles = yes

[Uploads]
   comment = Photos saved from an iPhone
   path = ${share_path}
   browseable = yes
   read only = no
   guest ok = no
   valid users = ${user_name}
   force user = appuser
   force group = appuser
   create mask = 0644
   directory mask = 0755
   force create mode = 0644
   force directory mode = 0755
   follow symlinks = no
   wide links = no
   delete readonly = no
   veto files = /*.cloud-disk-part/
   vfs objects = catia fruit streams_xattr worm
   worm:grace_period = ${grace}
EOF
