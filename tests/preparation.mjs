// Run the shipped browser script with a minimal DOM and no network APIs.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const page = readFileSync("prepare.html", "utf8");
assert.match(page, /default-src 'none'/);
assert.doesNotMatch(page, /fetch\(|XMLHttpRequest|PAYMENT_CONTEXT|localStorage|sessionStorage/);
const elements = Object.fromEntries(Array.from(page.matchAll(/id="(.*?)"/g), m => [m[1], {}]));
const file = {size: 100, arrayBuffer: async () => Buffer.from(process.argv[2], "base64")};
let downloaded;
const scope = {
  document: {
    getElementById: id => elements[id],
    createElement: () => ({click() { downloaded = this.href; }}),
  },
  createImageBitmap: async () => ({close() {}}),
  btoa, Blob, URL: {createObjectURL: blob => blob}, setTimeout: () => {},
};
vm.runInNewContext(page.split("<script>")[1].split("</script>")[0], scope);
for (const value of [0, 49, 1.5, NaN]) {
  await assert.rejects(scope.prepare(file, "x", value));
}
for (const text of ["  ", "x".repeat(1025)]) {
  await assert.rejects(scope.prepare(file, text, 1));
}
await assert.rejects(scope.prepare({...file, size: 655361}, "x", 1));
await assert.rejects(scope.prepare({...file, arrayBuffer: async () => [0]}, "x", 1));
elements.image.files = [file];
elements.prompt.value = "  describe  ";
elements.tokens.valueAsNumber = 24;
await elements.save.onclick();
assert.equal(downloaded.type, "application/json");
elements.clear.onclick();
assert.equal(elements.prompt.value, "");
process.stdout.write(await downloaded.text());
