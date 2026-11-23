// Usage: node ireal2musicxml.cjs <playlist> <xml_dir>
// <playlist>: a file holding an irealb:// (or irealbook://) link, or an HTML page containing one.
// Writes one <title>.musicxml plus one <title>.json (metadata) per song.
const fs = require('fs');
const path = require('path');
const { Playlist, Converter } = require('@music-i18n/ireal-musicxml');

const [input, outDir] = process.argv.slice(2);
if (!input || !outDir) {
  console.error('Usage: node ireal2musicxml.cjs <playlist> <xml_dir>');
  process.exit(1);
}
fs.mkdirSync(outDir, { recursive: true });
const playlist = new Playlist(fs.readFileSync(input, 'utf8'));
let ok = 0, failed = 0;
for (const song of playlist.songs) {
  const name = song.title.replace(/[\/\\:*?"<>|]/g, '-').trim();
  try {
    const xml = Converter.convert(song, { notation: 'rhythmic', logLevel: 4 });
    fs.writeFileSync(path.join(outDir, name + '.musicxml'), xml);
    fs.writeFileSync(path.join(outDir, name + '.json'), JSON.stringify({
      title: song.title, composer: song.composer, style: song.style,
      groove: song.groove, key: song.key, bpm: song.bpm,
    }));
    ok++;
  } catch (e) {
    failed++;
    console.error('FAILED', song.title, e.message);
  }
}
console.error(`${ok} songs converted to MusicXML, ${failed} failures, out of ${playlist.songs.length}`);
