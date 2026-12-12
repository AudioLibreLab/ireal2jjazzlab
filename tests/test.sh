#!/bin/sh
# Converts made-up songs and checks the files written. Usage: npm test
set -eu
here=$(cd "$(dirname "$0")/.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
fail() { echo "FAIL: $name: $*" >&2; exit 1; }
pass() { echo "ok - $name"; }

# convert <input> <out_dir>: runs the tool, which must succeed and print no error.
convert() {
  "$here/ireal2jjazzlab" "$1" "$2" > "$tmp/log" 2>&1 || { cat "$tmp/log" >&2; fail "the conversion failed"; }
  if grep -vE '^(.*: )?[0-9]+ (songs converted to MusicXML|\.sng files written), 0 failures' "$tmp/log" >&2; then
    fail "unexpected messages above"
  fi
}
# chords <sng>: the chord names of a song, in order.
chords() { grep -oE 'spChord [^>]*spName="[^"]*"' "$1" | sed -E 's/.*spName="//; s/"$//' | tr '\n' ' '; }
# expect <what> <got> <wanted>
expect() { [ "$2" = "$3" ] || fail "$1: got '$2', wanted '$3'"; }

# Old format (irealbook://): song = title=composer=style=key=n=chart
song() { printf '%s=Test Composer=Medium Swing=C=n=[T44C^7   |A-7   |D-7   |G7   Z' "$1"; }
one="irealbook://$(song 'Test One')===My Swing"
two="irealbook://$(song 'Test Two')===$(song 'Other Tune')===My Blues"

name="irealbook:// playlist: chords, tempo from the style, rhythm"
printf '%s\n' "$two" > "$tmp/two.txt"
convert "$tmp/two.txt" "$tmp/single"
[ -s "$tmp/single/Test Two.sng" ] && [ -s "$tmp/single/Other Tune.sng" ] || fail "missing songs: $(ls "$tmp/single")"
expect chords "$(chords "$tmp/single/Test Two.sng")" "CM7 Am7 Dm7 G7 "
expect tempo "$(grep -oE 'spTempo="[0-9]+"' "$tmp/single/Test Two.sng")" 'spTempo="130"'
grep -q "^Test Two	Medium Swing	jjSwing	A$" "$tmp/single/_report.tsv" || fail "report: $(cat "$tmp/single/_report.tsv")"
pass

# Format of the iReal Pro site (irealb://): title=composer==style=key=transpose=1r34LbKcu7chart=groove=bpm=repeats
# A chart of 51 characters or less is not scrambled.
name="irealb:// playlist: chords, tempo of the song, repeat"
printf 'irealb://%s\n' 'Test Three=Test Composer==Bossa Nova=C=0=1r34LbKcu7{T44C^7 |A-7 |D-7 |G7 }==140=0===My Bossa' > "$tmp/three.txt"
convert "$tmp/three.txt" "$tmp/irealb"
expect chords "$(chords "$tmp/irealb/Test Three.sng")" "CM7 Am7 Dm7 G7 "
expect tempo "$(grep -oE 'spTempo="[0-9]+"' "$tmp/irealb/Test Three.sng")" 'spTempo="140"'
grep -q "^Test Three	Bossa Nova	BossaNova2	A A$" "$tmp/irealb/_report.tsv" || fail "report: $(cat "$tmp/irealb/_report.tsv")"
pass

name="a page with several playlists: a folder for each"
printf '<p><a href="%s">Swing</a> <a href="%s">Blues</a></p>\n' "$one" "$two" > "$tmp/page.html"
convert "$tmp/page.html" "$tmp/several"
for f in "My Swing/Test One" "My Blues/Test Two" "My Blues/Other Tune"; do
  [ -s "$tmp/several/$f.sng" ] || fail "no $f.sng: $(ls -R "$tmp/several")"
done
pass

name="a page without playlist: an explanation, not a stack trace"
echo "<p>nothing here</p>" > "$tmp/empty.html"
if "$here/ireal2jjazzlab" "$tmp/empty.html" "$tmp/none" 2> "$tmp/log"; then fail "accepted"; fi
grep -q "No iReal Pro playlist" "$tmp/log" || fail "no explanation: $(cat "$tmp/log")"
pass
