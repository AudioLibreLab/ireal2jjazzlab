// Usage: node ireal2musicxml.cjs <playlist> <xml_dir>
// <playlist>: a file holding an irealb:// (or irealbook://) link, or an HTML page containing some.
// Writes one <title>.musicxml plus one <title>.json (metadata) per song, in a
// folder per playlist when there are several.
const fs = require('fs');
const path = require('path');
const { Playlist, Converter } = require('@music-i18n/ireal-musicxml');

const [input, outDir] = process.argv.slice(2);
if (!input || !outDir) {
  console.error('Usage: node ireal2musicxml.cjs <playlist> <xml_dir>');
  process.exit(1);
}
const fileName = s => s.replace(/[\/\\:*?"<>|]/g, '-').trim();

function convert(playlist, dir) {
  fs.mkdirSync(dir, { recursive: true });
  let ok = 0, failed = 0;
  for (const song of playlist.songs) {
    const name = fileName(song.title);
    try {
      const xml = Converter.convert(song, { notation: 'rhythmic', logLevel: 4 });
      fs.writeFileSync(path.join(dir, name + '.musicxml'), xml);
      fs.writeFileSync(path.join(dir, name + '.json'), JSON.stringify({
        title: song.title, composer: song.composer, style: song.style,
        groove: song.groove, key: song.key, bpm: song.bpm,
      }));
      ok++;
    } catch (e) {
      failed++;
      console.error('FAILED', song.title, e.message);
    }
  }
  const label = playlist.name ? fileName(playlist.name) + ': ' : '';
  console.error(`${label}${ok} songs converted to MusicXML, ${failed} failures, out of ${playlist.songs.length}`);
}

// The parser only reads the first link it is given: cut the input at each one.
const links = fs.readFileSync(input, 'utf8').match(/irealb(?:ook)?:\/\/(?:(?!irealb(?:ook)?:\/\/)[^"])*/g) || [];
if (!links.length) {
  console.error(`No iReal Pro playlist (irealb:// link) in ${input}`);
  process.exit(1);
}
for (const link of links) {
  const playlist = new Playlist(link);
  // A single song has no playlist name: it goes next to the folders.
  const folder = links.length > 1 && playlist.name ? fileName(playlist.name).replace(/^\.+/, '') : '';
  convert(playlist, path.join(outDir, folder));
}
