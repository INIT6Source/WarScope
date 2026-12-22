const test = require('node:test');
const assert = require('node:assert/strict');
const { detect, identify, label, key, unitLabel } = require('../devices.js');
const fixture = require('../examples/device-comparison.json');

const shuriken = 'CoD_Segfault WiFi-Shuriken';
const jhewitt = 'JHewitt rev3';
const records = fixture.results.map(r => ({
  device: r.brand + ' ' + r.model, uploadName: r.fileName, osRelease: r.osRelease,
  wifi: r.discovered, id: r.transid
}));

function totals(rows, view, aliases = new Map()) {
  const groups = new Map();
  for (const r of rows) {
    const name = label(r, aliases, view);
    groups.set(name, (groups.get(name) || 0) + r.wifi);
  }
  return [...groups.values()].sort((a, b) => a - b);
}

test('Shurikens keep identity across releases and timestamped uploads', async () => {
  const [first, updated, other] = await identify(records);
  assert.equal(key(first), key(updated));
  assert.notEqual(key(first), key(other));
  assert.equal(first.unit.id, '2BTEST000001');
  assert.equal(first.unit.label, unitLabel(key(first)));
  assert.equal(first.type, shuriken);
  assert.ok(!key(first).includes(first.unit.id));
  assert.ok(!first.unit.label.includes(first.unit.id));
  assert.equal(key((await identify([records[1]]))[0]), key(first));
});

test('Release formats and inline model suffixes resolve to the same unit', async () => {
  const cases = [
    {device: shuriken, osRelease: '(0.2-aa:bb:cc:12:34:56)'},
    {device: shuriken + ' (0.3-AABBCC123456)'},
    {device: shuriken, osRelease: 'v1.2.3-AA-BB-CC-12-34-56'}
  ];
  const result = await identify(cases);
  assert.equal(new Set(result.map(key)).size, 1);
  assert.ok(result.every(r => r.unit && r.type === shuriken));
  assert.deepEqual(cases[1], {device: shuriken + ' (0.3-AABBCC123456)'});
  assert.equal(detect({device: shuriken + ' (0.3-ABC123)', osRelease:'0.2-DEF456'}).id, undefined);
});

test('JHewitt uses only the ID between the date and the wd3 sequence', async () => {
  const [a, b, c] = (await identify(records)).slice(3);
  assert.equal(a.unit.id, 'JWTEST000001');
  assert.equal(key(a), key(b));
  assert.notEqual(key(a), key(c));
  const mod = {device: jhewitt + ' 5GHz (mod)', uploadName:'folder/2026-11-21_JWTEST000001__wd3-428.CSV.gz'};
  const [changed] = await identify([mod]);
  assert.equal(key(a), key(changed));
  assert.equal(changed.type, mod.device);
  assert.equal(detect({uploadName: mod.uploadName}).id, a.unit.id);
});

test('Known filename patterns support missing model data and opaque IDs', async () => {
  const shFile = 'Shuriken_20261211110505.csv';
  const jhFile = '2026-12-10_Rack_A__wd3-042.csv';
  const rows = await identify([
    {device: shFile, uploadName: shFile, osRelease: '0.2-Rack_A'},
    {device: jhFile, uploadName: jhFile},
    {device: shFile, uploadName: shFile},
    {device: jhewitt, uploadName: '2026-12-10__wd3-042.csv'}
  ]);
  assert.deepEqual(rows.map(r => r.unit?.id), ['Rack_A', 'Rack_A', undefined, undefined]);
  assert.deepEqual(rows.map(r => r.type), ['WiFi-Shuriken', jhewitt, 'WiFi-Shuriken', jhewitt]);
  assert.ok(rows.every(r => !label(r, new Map()).includes('Rack_A')));
});

test('Same ID string in different families stays separate', async () => {
  const [s, j] = await identify([
    {device: shuriken, osRelease:'1.0-ABC123'},
    {device: jhewitt, uploadName:'2026-11-21_ABC123__wd3-1.csv'}
  ]);
  assert.ok(s.unit && j.unit);
  assert.notEqual(key(s), key(j));
});

test('No inference from arbitrary filenames, counters, other models or missing IDs', async () => {
  const unrecognized = [
    ...['0.2','0.2-','0.2-beta','0.2-rc1','0.2-unknown','0.2-000000','2BTEST000001'].map(osRelease => ({device: shuriken, osRelease})),
    {device: jhewitt, uploadName:'2026-11-21__wd3-428.csv'},
    {device: jhewitt, uploadName:'2026-11-21_TEST__wd3-428.csv.bak'},
    {device: 'M5Stack M5Atom', osRelease:'0.2-ABC123', uploadName:'2026-11-21_ABC123__wd3-8.csv'},
    {device: 'Google Pixel 7a', osRelease:'14.1-123456'},
    {device: 'Kismet Kismet', uploadName:'kismet-20261211.csv'}
  ];
  for (const row of await identify(unrecognized)) {
    assert.equal(row.unit, null);
    assert.equal(key(row), row.device);
  }
});

test('Eight uploads, four identifiable units and one unresolved group conserve totals', async () => {
  const original = structuredClone(records);
  const rows = await identify(records);
  assert.deepEqual(records, original);
  assert.equal(rows.filter(r => r.unit).length, 6);
  assert.deepEqual(totals(rows, 'unit'), [20, 60, 90, 120, 150]);
  assert.deepEqual(totals(rows, 'type'), [20, 180, 240]);
  assert.deepEqual(totals(rows, 'saved'), totals(rows, 'unit'));
});

test('Unit overrides, legacy model and exact filename aliases, and restore are independent', async () => {
  const rows = await identify(records);
  const [a, b, c, d] = rows;
  const aliases = new Map([[shuriken, 'Old group'], [d.uploadName, 'Older name']]);
  assert.equal(label(a, aliases), 'Old group');
  assert.equal(label(d, aliases), 'Older name');
  aliases.set(key(a), 'Left');
  assert.equal(label(b, aliases), 'Left');
  assert.equal(label(c, aliases), 'Old group');
  assert.equal(label(a, aliases, 'type'), shuriken);
  assert.equal(label(a, aliases, 'unit'), a.unit.label);
  aliases.set(key(c), 'Left');
  assert.equal(label(c, aliases), 'Left');
  assert.notEqual(label(c, aliases, 'unit'), label(a, aliases, 'unit'));
  aliases.delete(key(a));
  assert.equal(label(a, aliases), 'Old group');
  assert.equal(label(c, aliases), 'Left');
});

test('pattern matching supports filenames, wildcards, substring and regex', () => {
  const {matchingKeys, matcher} = require('../devices.js');
  const rows = [{device:'A-B-AtomWigler'}, {device:'C-D-AtomWigler'}, {device:'Other',uploadName:'x.csv'}];
  assert.equal(matchingKeys(rows,'wildcard','*-*-AtomWigler').size,2);
  assert.equal(matchingKeys(rows,'substring','atomwigler').size,2);
  assert.equal(matchingKeys(rows,'regex','^[AC]-[BD]-AtomWigler$').size,2);
  assert.equal(matchingKeys(rows,'wildcard','*.csv').size,1);
  assert.equal(matcher('wildcard','x.csv')('xAcsv'),false);
  assert.throws(()=>matcher('regex','['));
});
test('rules preserve manual aliases and skip conflicting targets', () => {
  const {resolveRules,validateRules} = require('../devices.js');
  const rows = [{device:'A-AtomWigler'}, {device:'B-AtomWigler'}];
  const rule = {mode:'substring',pattern:'AtomWigler',target:'Atoms',enabled:true};
  const aliases = new Map([['A-AtomWigler','Manual']]);
  const result = resolveRules(rows,aliases,validateRules([rule]));
  assert.equal(result.aliases.get('A-AtomWigler'),'Manual');
  assert.equal(result.aliases.get('B-AtomWigler'),'Atoms');
  assert.equal(aliases.size,1);
  const conflict = resolveRules(rows,aliases,[rule,{...rule,target:'Other'}]);
  assert.ok(conflict.conflicts.has('B-AtomWigler'));
  assert.equal(conflict.aliases.has('B-AtomWigler'),false);
  assert.equal(resolveRules(rows,aliases,[{...rule,enabled:false}]).aliases.size,1);
});
