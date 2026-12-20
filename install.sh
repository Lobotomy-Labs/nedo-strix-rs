#!/bin/sh
# Install nedo-strix-rs: build the Rust `nedo-cli` binary into ~/.local/bin, install the Lobotomy Labs
# plugin `nedo` (slash /nedo, dashboard route + page, native desktop half) and the engineering/nedo
# skill. Safe to run again. Needs Rust (rustup.rs) and a Vulkan GPU driver at run time.
#
# PREFIX overrides ~/.local; LOBOTOMY_HOME overrides ~/.lobotomy; NEDO_SKILLS_DIR overrides
# ~/.agents/skills/engineering; NEDO_DESKTOP_PLUGINS overrides ~/.lobotomy/desktop-plugins.
set -eu
here=$(cd "$(dirname "$0")" && pwd)
prefix=${PREFIX:-$HOME/.local}
lobotomy_home=${LOBOTOMY_HOME:-$HOME/.lobotomy}
skills_dir=${NEDO_SKILLS_DIR:-$HOME/.agents/skills/engineering}
desktop_dir=${NEDO_DESKTOP_PLUGINS:-$lobotomy_home/desktop-plugins}

command -v cargo >/dev/null 2>&1 || { echo "missing: cargo (install Rust from rustup.rs)" >&2; exit 1; }

echo "== build nedo-cli"
cargo build --release --locked --manifest-path "$here/Cargo.toml" -p nedo-cli
bin="$here/target/release/nedo-cli"

echo "== install binary"
mkdir -p "$prefix/bin"
cp "$bin" "$prefix/bin/nedo-cli.new"
chmod 755 "$prefix/bin/nedo-cli.new"
mv -f "$prefix/bin/nedo-cli.new" "$prefix/bin/nedo-cli"
echo "   $prefix/bin/nedo-cli"

echo "== install Lobotomy Labs plugin"
plugin_dst="$lobotomy_home/plugins/nedo"
mkdir -p "$plugin_dst/dashboard/dist" "$plugin_dst/desktop"
cp "$here/plugin/plugin.yaml" "$here/plugin/__init__.py" "$here/plugin/nedo.py" "$plugin_dst/"
cp "$here/plugin/dashboard/plugin_api.py" "$here/plugin/dashboard/manifest.json" "$plugin_dst/dashboard/"
cp "$here/plugin/dashboard/dist/index.js" "$plugin_dst/dashboard/dist/"
cp "$here/plugin/desktop/plugin.js" "$plugin_dst/desktop/"
echo "   $plugin_dst"

echo "== install native desktop half"
mkdir -p "$desktop_dir/nedo"
cp "$here/plugin/desktop/plugin.js" "$desktop_dir/nedo/plugin.js"
echo "   $desktop_dir/nedo/plugin.js"

echo "== install skill"
mkdir -p "$skills_dir/nedo"
cp "$here/skills/nedo/SKILL.md" "$skills_dir/nedo/SKILL.md"
echo "   $skills_dir/nedo/SKILL.md"

if command -v lobotomy >/dev/null 2>&1; then
  lobotomy plugins enable nedo >/dev/null 2>&1 || true
fi

echo
echo "nedo installed. Next: nedo-cli info · nedo-cli parity · slash /nedo info · dashboard /nedo"
