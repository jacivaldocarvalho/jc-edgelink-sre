# frr_base must be the verified offline OCI layout for the pinned upstream image.
FROM frr_base

RUN --network=none --mount=type=bind,source=.,target=/offline,readonly \
    set -eu; \
    cd /offline/apks; \
    awk '!/^#/ && NF == 5 { print $1 "  " $4 }' ../packages.lock | sha256sum -c -; \
    test "$(find . -maxdepth 1 -type f | wc -l)" -eq "$(awk '!/^#/ && NF == 5 {n++} END {print n}' ../packages.lock)"; \
    apk --no-network --repositories-file /dev/null --no-cache add --upgrade ./*.apk; \
    awk -F: '/^P:/{p=$2} /^V:/{print p, $2}' /lib/apk/db/installed > /tmp/frr-installed-versions; \
    while read -r hash package version filename source; do \
        case "$hash" in ''|\#*) continue ;; esac; \
        grep -Fx "$package $version" /tmp/frr-installed-versions; \
    done < ../packages.lock; \
    rm /tmp/frr-installed-versions; \
    grep -Eq '^3[.]22[.]' /etc/alpine-release
