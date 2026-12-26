#!/bin/sh
# NexHub setup for Linux, macOS and WSL. Installs only the hub itself.
#   curl -fsSL https://raw.githubusercontent.com/md46-rgb/NexHub/main/setup.sh | sh
set -eu
main() {
    url="${NEXHUB_URL:-https://raw.githubusercontent.com/md46-rgb/NexHub/main}"
    dir="$HOME/.nexhub/app"
    bin="$HOME/.local/bin"
    die() { printf 'Error: %s\n' "$*" >&2; exit 1; }
    command -v curl >/dev/null 2>&1 || die "curl is needed."
    python="$(command -v python3)" || die "Python 3.8 or newer is needed: https://www.python.org/downloads/"
    "$python" -c 'import sys; sys.exit(sys.version_info < (3, 8))' || die "Python 3.8 or newer is needed."
    tmp="$(mktemp -d)"
    trap 'rm -rf "$tmp"' EXIT
    for file in nexhub.py apps.json; do
        curl -fsSL --retry 3 -o "$tmp/$file" "$url/$file" || die "could not download $file."
    done
    "$python" "$tmp/nexhub.py" --version >/dev/null || die "NexHub does not run here."
    mkdir -p "$dir" "$bin"
    cp "$tmp/nexhub.py" "$tmp/apps.json" "$dir/"
    printf '#!/bin/sh\nexec "%s" "%s/nexhub.py" "$@"\n' "$python" "$dir" > "$bin/nexhub"
    chmod 755 "$bin/nexhub"
    echo "NexHub is installed. No other app was downloaded."
    case ":$PATH:" in
        *":$bin:"*) echo "Next, choose your apps: nexhub setup" ;;
        *) echo "Next, run these two lines:"
           echo "  export PATH=\"$bin:\$PATH\""
           echo "  nexhub setup" ;;
    esac
}
main
