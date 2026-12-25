// Run the shipped browser script with a minimal DOM and no network APIs.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const page = readFileSync("prepare.html", "utf8");
assert.match(page, /default-src 'none'/);
assert.doesNotMatch(page, /fetch\(|XMLHttpRequest|PAYMENT_CONTEXT|localStorage|sessionStorage/);
const elements = Object.fromEntries(Array.from(page.matchAll(/id="(.*?)"/g), m => [m[1], {}]));
function fixture(encoded) {
  const bytes = Buffer.from(encoded, "base64");
  return {size: bytes.length, arrayBuffer: async () => bytes};
}
const [file, jpeg, ...invalidImages] = process.argv.slice(2).map(fixture);
let decodes = 0;
let downloaded;
const scope = {
  document: {
    getElementById: id => elements[id],
    createElement: () => ({click() { downloaded = this.href; }}),
  },
  createImageBitmap: async () => {
    decodes++;
    return {width: 2, height: 2, close() {}};
  },
  btoa, Blob, URL: {createObjectURL: blob => blob}, setTimeout: () => {},
};
vm.runInNewContext(page.split("<script>")[1].split("</script>")[0], scope);
for (const value of [0, 49, 1.5, NaN]) {
  await assert.rejects(scope.prepare(file, "x", value));
}
for (const text of ["  ", "x".repeat(1025), "a\0b"]) {
  await assert.rejects(scope.prepare(file, text, 1));
}
await assert.rejects(scope.prepare({...file, size: 655361}, "x", 1));
await assert.rejects(scope.prepare({...file, arrayBuffer: async () => [0]}, "x", 1));
assert.equal(invalidImages.length, 4);
for (const invalid of invalidImages) {
  await assert.rejects(scope.prepare(invalid, "x", 1), /4,096|Animated PNG/);
}
assert.equal(decodes, 0, "invalid input must be refused before bitmap creation");
assert.equal((await scope.prepare(jpeg, "x", 1)).image_b64, process.argv[3]);
elements.image.files = [file];
elements.prompt.value = "  describe  ";
elements.tokens.valueAsNumber = 24;
await elements.save.onclick();
assert.equal(downloaded.type, "application/json");
elements.clear.onclick();
assert.equal(elements.prompt.value, "");
process.stdout.write(await downloaded.text());
