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
# The chart is scrambled like real songs: in each block of 50 characters, while more than
# 51 remain, characters 0-4 and 10-23 are swapped with 49-45 and 39-26 (swapping twice
# restores them). XyQ and LZ stand for spaces and a bar line.
name="irealb:// playlist (scrambled chart): chords, tempo of the song, repeat, sections"
chart='{*AT44C^7XyQLZA-7XyQLZD-7XyQLZG7XyQ}*BF^7XyQLZBb7XyQLZE-7XyQLZA7XyQLZD-7XyQLZG7XyQLZC^7XyQLZC^7XyQZ'
scrambled=$(node -e '
const swap = s => { const t = s.split(""); for (const [a, b] of [[0, 5], [10, 24]]) for (let e = a; e < b; e++) { t[49 - e] = s[e]; t[e] = s[49 - e]; } return t.join(""); };
let s = process.argv[1], out = "";
while (s.length > 51) { out += swap(s.substring(0, 50)); s = s.substring(50); }
process.stdout.write(out + s);' "$chart")
[ "$scrambled" != "$chart" ] || fail "the chart was not scrambled"
printf 'irealb://%s\n' "Test Three=Test Composer==Bossa Nova=C=0=1r34LbKcu7$scrambled==140=0===My Bossa" > "$tmp/three.txt"
convert "$tmp/three.txt" "$tmp/irealb"
expect chords "$(chords "$tmp/irealb/Test Three.sng")" "CM7 Am7 Dm7 G7 FM7 Bb7 Em7 A7 Dm7 G7 CM7 CM7 "
expect tempo "$(grep -oE 'spTempo="[0-9]+"' "$tmp/irealb/Test Three.sng")" 'spTempo="140"'
grep -q "^Test Three	Bossa Nova	BossaNova2	A A B$" "$tmp/irealb/_report.tsv" || fail "report: $(cat "$tmp/irealb/_report.tsv")"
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
