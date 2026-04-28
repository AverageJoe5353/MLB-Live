#!/usr/bin/env sh
set -eu

APP_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
BIN_DIR="${HOME}/.local/bin"
BIN_PATH="${BIN_DIR}/mlblive"

mkdir -p "$BIN_DIR"

cat > "$BIN_PATH" <<EOF
#!/usr/bin/env sh
exec python3 "$APP_DIR/mlblive.py" "\$@"
EOF

chmod +x "$BIN_PATH"

printf 'Installed mlblive to %s\n' "$BIN_PATH"
case ":$PATH:" in
    *":$BIN_DIR:"*) ;;
    *)
        printf 'Add %s to your PATH if the mlblive command is not found.\n' "$BIN_DIR"
        ;;
esac
