#!/bin/sh
# Converts made-up songs and checks the files written. Usage: npm test
set -eu
here=$(cd "$(dirname "$0")/.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
fail() { echo "FAIL: $*" >&2; exit 1; }

song() { printf '%s=Test Composer=Medium Swing=C=n=[T44C^7   |A-7   |D-7   |G7   Z' "$1"; }
one="irealbook://$(song 'Test One')===My Swing"
two="irealbook://$(song 'Test Two')===$(song 'Other Tune')===My Blues"

# One playlist: its songs go straight in the folder.
printf '%s\n' "$two" > "$tmp/two.txt"
"$here/ireal2jjazzlab" "$tmp/two.txt" "$tmp/single" 2> "$tmp/log" || { cat "$tmp/log"; fail "one playlist"; }
[ -s "$tmp/single/Test Two.sng" ] && [ -s "$tmp/single/Other Tune.sng" ] || fail "one playlist: $(ls -R "$tmp/single")"

# A page with several playlists: a folder for each.
printf '<p><a href="%s">Swing</a> <a href="%s">Blues</a></p>\n' "$one" "$two" > "$tmp/page.html"
"$here/ireal2jjazzlab" "$tmp/page.html" "$tmp/several" 2> "$tmp/log" || { cat "$tmp/log"; fail "several playlists"; }
for f in "My Swing/Test One" "My Blues/Test Two" "My Blues/Other Tune"; do
  [ -s "$tmp/several/$f.sng" ] || fail "several playlists, no $f.sng: $(ls -R "$tmp/several")"
done

# No playlist: an explanation, not a stack trace.
echo "<p>nothing here</p>" > "$tmp/empty.html"
if "$here/ireal2jjazzlab" "$tmp/empty.html" "$tmp/none" 2> "$tmp/log"; then fail "a page without playlist is accepted"; fi
grep -q "No iReal Pro playlist" "$tmp/log" || fail "no explanation: $(cat "$tmp/log")"
echo "ok"
