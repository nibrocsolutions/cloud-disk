# SMB share of Uploads for a large iPhone copy. amd64 and arm64.
FROM debian:bookworm-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends samba samba-vfs-modules \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir -p /disk/Uploads

COPY render.sh entrypoint.sh /
RUN chmod 755 /render.sh /entrypoint.sh

EXPOSE 445

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD smbcontrol smbd ping || exit 1

ENTRYPOINT ["/entrypoint.sh"]
