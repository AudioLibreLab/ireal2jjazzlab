# ireal2jjazzlab

Convert [iReal Pro](https://www.irealpro.com/) playlists into native
[JJazzLab](https://www.jjazzlab.org/) songs (`.sng`), in one batch, without going through
JJazzLab's graphical import.

A whole playlist such as the community "Jazz 1460" (about 1,460 standards) converts in a few
seconds. The resulting files open directly with **File > Open** in JJazzLab.

## Quick start

Install what it needs:

```sh
# Ubuntu, Debian
sudo apt install git curl nodejs npm python3

# Fedora
sudo dnf install git curl nodejs npm python3

# Arch
sudo pacman -S git curl nodejs npm python
```

Then copy and paste this: it gets the main playlists from the iReal Pro site and converts them
all into `~/JJazzLab/iReal`.

```sh
git clone https://github.com/AudioLibreLab/ireal2jjazzlab.git
cd ireal2jjazzlab
npm install
curl -fL -o main-playlists.html https://www.irealpro.com/main-playlists/
./ireal2jjazzlab main-playlists.html ~/JJazzLab/iReal
```

In JJazzLab: **File > Open**, and pick a song in one of the folders:

| Folder        | Songs |
|---------------|-------|
| Jazz 1460     | 1,459 |
| Pop 400       | 398   |
| Brazilian 220 | 220   |
| Blues 50      | 54    |
| Latin 50      | 50    |
| Country 50    | 50    |

(December 2026; a song in several parts counts once.)

## What is converted

- **Chords**, with their position in the bar. Every chord name is mapped to a symbol
  JJazzLab can parse (e.g. `C°7` → `Cdim7`, `C7susadd3` → `C7sus`).
- **Form**: repeats, 1st/2nd/3rd endings, D.C., D.S., To Coda and Fine are followed. The chart
  is stored once, split into sections (A, B, Coda...), and the played form becomes the JJazzLab
  *song structure* (e.g. `A A B A Coda`).
- **Time signatures**: 2/4, 3/4, 4/4, 5/4, 6/4, 6/8, 12/8, including changes inside a song.
- **Rhythm**: chosen from the iReal style and the time signature:

  | iReal style                 | JJazzLab rhythm  | Default tempo |
  |-----------------------------|------------------|---------------|
  | Swing (slow / medium / up)  | jjSwing          | 100–230       |
  | Ballad                      | CoolJazzBallad   | 70            |
  | Waltz (3/4)                 | JazzWaltz (Slow / Med / Fast) | 100–200 |
  | Bossa Nova, Latin           | BossaNova2       | 140–180       |
  | Samba                       | Samba_3          | 180           |
  | Funk                        | JazzFunk         | 100           |
  | Shuffle                     | SimpleShuffle    | 110           |
  | Even 8ths, Rock, Pop        | Cool8Beat        | 120           |
  | 5/4                         | Five-Four        | 170           |

  These rhythms ship with JJazzLab 5. For other time signatures (2/4, 6/4, 6/8, 12/8),
  JJazzLab falls back to its default rhythm for that time signature.

## Limitations

- Most iReal playlists carry no tempo: a default tempo is set from the style (see the table
  above). Adjust it in JJazzLab.
- No `.mix` file is written: JJazzLab creates a default mix when a song is opened.
- Melodies, lyrics and text annotations are not converted; only the chord chart and its form.
- The conversion was checked against the whole "Jazz 1460" playlist: all files are valid, and
  every chord name is accepted by JJazzLab's own chord parser. Only a few songs have been
  opened and played in JJazzLab so far: please report any song that does not load.

## Requirements

- [Node.js](https://nodejs.org/) 18 or later
- Python 3.9 or later (standard library only)
- JJazzLab 5.x (tested with 5.2.1)

## Installation

See [Quick start](#quick-start). `npm install` fetches
[ireal-musicxml](https://github.com/infojunkie/ireal-musicxml) (iReal Pro → MusicXML parser).

## Getting a playlist

This repository ships **no songs**: most charts are copyrighted standards. Get the playlists
yourself:

- **Main playlists**: the [Main Playlists](https://www.irealpro.com/main-playlists/) page of the
  iReal Pro site has Jazz 1460, Brazilian 220, Latin 50, Blues 50, Pop 400 and Country 50. Save the
  page (or use the `curl` command of the quick start) to convert them all, or copy the address of
  one link, starting with `irealb://`, into a text file, e.g. `jazz1460.txt`.
- **More songs**: the [iReal Pro forums](https://forums.irealpro.com/), where members share their
  charts as links of the same kind.
- **From the iReal Pro app**: share a song or a playlist as an *HTML* file (iReal Pro
  "Share > HTML"). The HTML file can be used as is.

Both forms are accepted: a text file containing the `irealb://` (or `irealbook://`) link, or an
HTML page containing some. With several playlists, each one gets its own folder.

## Usage

```sh
./ireal2jjazzlab jazz1460.txt ~/JJazzLab/jazz1460
```

Then in JJazzLab: **File > Open** and pick any `.sng` in that folder.

A `_report.tsv` file is written next to the songs, listing for each one its iReal style, the
chosen JJazzLab rhythm(s) and the resulting form.

The two steps can also be run separately:

```sh
node ireal2musicxml.cjs jazz1460.txt xml/     # iReal Pro -> MusicXML (+ .json metadata)
python3 musicxml2sng.py xml/ sng/             # MusicXML -> JJazzLab .sng
```

The intermediate MusicXML files are useful on their own, e.g. for MuseScore.

## How it works

1. `ireal2musicxml.cjs` decodes the playlist with `ireal-musicxml` and writes one MusicXML
   file per song, plus a small JSON file with its metadata (title, composer, style, tempo).
2. `musicxml2sng.py` reads each MusicXML file, splits the chart into sections at rehearsal
   marks, repeats, endings, segno/coda and time signature changes, computes the playing order,
   then writes the JJazzLab song: the chord leadsheet (sections and chords) and the song
   structure (one song part per section played).

## License

GPL-3.0-only, see [LICENSE](LICENSE). This project depends on
[ireal-musicxml](https://github.com/infojunkie/ireal-musicxml) by Karim Ratib, also GPL-3.0.

iReal Pro is a trademark of Technimo LLC. JJazzLab is developed by Jerome Lelasseux. This
project is not affiliated with either.
