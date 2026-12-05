// Offline make.fun entry: copy the pre-rendered newspaper without network access.
import { copyFileSync, readFileSync } from 'node:fs';
import { join } from 'node:path';

const image = new URL('./entry.png', import.meta.url);
const bytes = readFileSync(image);
const signature = Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]);
if (!bytes.subarray(0, 8).equals(signature)) throw new Error('Expected PNG');
const width = bytes.readUInt32BE(16);
const height = bytes.readUInt32BE(20);
if (bytes.length > 1048576 || width < 1 || height < 1 || width > 1024 || height > 1024) {
  throw new Error(`Image exceeds gate: ${width}x${height}, ${bytes.length} bytes`);
}
copyFileSync(image, join(process.env.MAKEFUN_OUTPUT_DIR ?? '/output', 'entry.png'));
