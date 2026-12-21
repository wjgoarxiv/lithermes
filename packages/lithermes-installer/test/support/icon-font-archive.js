const crypto = require("node:crypto");
const zlib = require("node:zlib");
const { PINS } = require("../../src/lib/iconFont");

const sha = (bytes) => crypto.createHash("sha256").update(bytes).digest("hex");
const TTF = "SymbolsNerdFontMono-Regular.ttf";
const LICENCE = "SymbolsNerdFontMono-LICENSE.txt";

// A small archive in the published one's shape: a deflated font and a stored licence.
function zip(entries) {
  const locals = [];
  const central = [];
  let at = 0;
  for (const { name, data, method = 8, size = data.length } of entries) {
    const body = method === 8 ? zlib.deflateRawSync(data) : data;
    const label = Buffer.from(name);
    const local = Buffer.alloc(30);
    local.writeUInt32LE(0x04034b50, 0);
    local.writeUInt16LE(method, 8);
    local.writeUInt32LE(body.length, 18);
    local.writeUInt32LE(size, 22);
    local.writeUInt16LE(label.length, 26);
    const entry = Buffer.alloc(46);
    entry.writeUInt32LE(0x02014b50, 0);
    entry.writeUInt16LE(method, 10);
    entry.writeUInt32LE(body.length, 20);
    entry.writeUInt32LE(size, 24);
    entry.writeUInt16LE(label.length, 28);
    entry.writeUInt32LE(at, 42);
    locals.push(local, label, body);
    central.push(entry, label);
    at += 30 + label.length + body.length;
  }
  const directory = Buffer.concat(central);
  const end = Buffer.alloc(22);
  end.writeUInt32LE(0x06054b50, 0);
  end.writeUInt16LE(entries.length, 10);
  end.writeUInt32LE(directory.length, 12);
  end.writeUInt32LE(at, 16);
  return Buffer.concat([...locals, directory, end]);
}
const FONT = Buffer.from("a small stand-in font ".repeat(40));
const TEXT = Buffer.from("the licence\n");
const ARCHIVE = zip([{ name: "README.md", data: Buffer.from("read me") }, { name: TTF, data: FONT }, { name: "LICENSE", data: TEXT, method: 0 }]);
const pinsFor = (archive) => ({
  ...PINS, archiveSha256: sha(archive),
  files: [{ entry: TTF, name: TTF, sha256: sha(FONT) }, { entry: "LICENSE", name: LICENCE, sha256: sha(TEXT) }],
});


module.exports = { ARCHIVE, FONT, LICENCE, TEXT, TTF, pinsFor, sha, zip };
