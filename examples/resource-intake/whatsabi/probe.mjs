import assert from "node:assert/strict";
import { whatsabi } from "@shazow/whatsabi";

// Constants independently checked with Keccak-256, not SHA3-256.
const expected = ["0xc2985578", "0x0423a132"]; // foo(), bar(uint256)
// CALLDATALOAD, SHR 224, two comparisons, fallback REVERT, then two JUMPDEST/STOP bodies.
const dispatcher = "0x60003560e01c8063c298557814601e5780630423a13214602057600080fd5b005b00";
const bytes = Buffer.from(dispatcher.slice(2), "hex");
assert.equal(bytes[0x1e], 0x5b);
assert.equal(bytes[0x20], 0x5b);
const selectors = whatsabi.selectorsFromBytecode(dispatcher);
const abi = whatsabi.abiFromBytecode(dispatcher);
assert.deepEqual(selectors, expected);
assert.deepEqual(abi.map(({type, selector}) => [type, selector]), expected.map(selector => ["function", selector]));
// Entry recovery does not supply original names or parameter types.
assert.ok(abi.every(entry => entry.name === undefined && entry.inputs === undefined));

// Original malformed table: selector-pattern matches survive invalid jump targets.
const malformed = "0x63c29855788114600e57630423a1328114601657600080fd5b5b";
const malformedSelectors = whatsabi.selectorsFromBytecode(malformed);
const malformedAbi = whatsabi.abiFromBytecode(malformed);
assert.deepEqual(malformedSelectors, expected);
assert.deepEqual(malformedAbi, []);
const loneSelectors = whatsabi.selectorsFromBytecode("0x63deadbeef00");
assert.deepEqual(loneSelectors, []);

process.stdout.write(JSON.stringify({
  selectors,
  abi,
  malformed: {selectors: malformedSelectors, abi: malformedAbi},
  lone_push4: loneSelectors,
}) + "\n");
