/* Identify the uploader in WiGLE transaction metadata. Never use the upload
   sequence, transaction ID or observation data as a hardware identifier. */
const WarScopeDevices = (() => {
  'use strict';

  const families = { shuriken: 'WiFi-Shuriken', jhewitt: 'JHewitt' };
  const prefix = 'warscope.unit.v1:';
  const shuriken = /\b(?:wi[ -]?fi[ _-]*)?shuriken\b/i;
  const jhewitt = /\b(?:j[ ._-]*hewitt|wardriver\.uk)\b/i;
  const wd3 = /^\d{4}-\d{2}-\d{2}_([a-z0-9:_-]+)__wd3-\d+\.csv(?:\.gz)?$/i;
  const version = /^v?\d+(?:\.\d+){1,3}(?:-([a-z0-9:_-]+))?$/i;

  function hardwareId(value) {
    const id = String(value ?? '').trim();
    if (!/^[a-z0-9]+(?:[:_-][a-z0-9]+)*$/i.test(id) || id.length > 64) return '';
    if (/^(?:unknown|undefined|null|none|n-a|default|stable|release|dev|debug|test|(?:alpha|beta|rc)\d*|0+)$/i.test(id)) return '';
    // Equivalent representations of a hexadecimal ID should survive a
    // formatting change. Preserve case for opaque, non-hex identifiers.
    const normalized = /^(?:[a-f0-9]{2}[:-]){5}[a-f0-9]{2}$/i.test(id)
      ? id.replace(/[:-]/g, '') : id;
    if (/^0+$/.test(normalized)) return '';
    return /^[0-9a-f]+$/i.test(normalized) ? normalized.toUpperCase() : normalized;
  }

  // Also handles labels such as "WiFi-Shuriken (0.2-ABC123)" when the
  // release is part of the displayed model instead of a separate field.
  function detect({ device, uploadName, osRelease }) {
    const file = (uploadName || '').split(/[\\/]/).pop();
    const reported = device === uploadName ? '' : (device || '').trim();
    const match = wd3.exec(file);
    if (shuriken.test(reported) || (!reported && /^shuriken_\d+\.csv(?:\.gz)?$/i.test(file))) {
      let type = reported || families.shuriken;
      const suffix = /\s*\(([^()]*)\)\s*$/.exec(type);
      const embedded = suffix && version.exec(suffix[1].trim());
      if (embedded) type = type.slice(0, suffix.index).trim() || families.shuriken;
      const release = String(osRelease || '').trim().replace(/^\((.*)\)$/, '$1').trim();
      const fromRelease = hardwareId(version.exec(release)?.[1]);
      const fromLabel = hardwareId(embedded?.[1]);
      if (fromRelease && fromLabel && fromRelease !== fromLabel) return { type };
      const id = fromRelease || fromLabel;
      if (id) return { type, family: 'shuriken', id, source: fromRelease ? 'Firmware' : 'Model' };
      return { type };
    }
    if (match && (!reported || jhewitt.test(reported))) {
      const type = reported || 'JHewitt rev3';
      const id = hardwareId(match[1]);
      if (id) return { type, family: 'jhewitt', id, source: 'Filename' };
      return { type };
    }
    return { type: device || file || 'Unknown upload' };
  }

  // Store a family-scoped digest in alias backups. Only the device manager
  // needs access to the original ID. The short code is a display label.
  async function unitKey(family, id) {
    const bytes = new TextEncoder().encode(family + ':' + id);
    const digest = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes));
    return prefix + family + ':' + Array.from(digest, b => b.toString(16).padStart(2, '0')).join('');
  }

  function unitLabel(key, length = 10) {
    if (!key.startsWith(prefix)) return key;
    const [family, digest] = key.slice(prefix.length).split(':');
    if (!Object.hasOwn(families, family) || !/^[a-f0-9]{64}$/.test(digest)) return key;
    return families[family] + ' · ' + digest.slice(0, length).toUpperCase();
  }

  async function identify(records) {
    const units = new Map();
    const results = records.map(record => {
      const { type, family, id, source } = detect(record);
      let unit = null;
      if (id) {
        const token = family + ':' + id;
        if (!units.has(token)) units.set(token, { family, id, source });
        unit = units.get(token);
      }
      return { ...record, type, unit };
    });
    // One digest per distinct unit even when importing a long upload history.
    await Promise.all(Array.from(units.values(), async unit => {
      unit.key = await unitKey(unit.family, unit.id);
      unit.label = unitLabel(unit.key);
    }));
    const labels = new Map();
    for (const unit of units.values()) {
      const other = labels.get(unit.label);
      if (other) {
        // Do not silently merge devices if display codes happen to collide.
        unit.label = unitLabel(unit.key, 64);
        other.label = unitLabel(other.key, 64);
      } else {
        labels.set(unit.label, unit);
      }
    }
    return results;
  }

  function key(row) {
    return row.unit?.key || row.type || row.device;
  }

  function label(row, aliases, group = 'saved') {
    const type = row.type || row.device;
    if (group === 'type') return type;
    const individual = row.unit?.label || type;
    if (group === 'unit') return individual;
    return aliases.get(key(row)) || aliases.get(row.device) || aliases.get(type)
      || aliases.get(row.uploadName) || individual;
  }

  function matcher(mode, pattern) {
    if (typeof pattern !== 'string' || !pattern.trim() || pattern.length > 256) throw Error('Enter a pattern of 1–256 characters.');
    if (mode === 'substring') return value => String(value).toLowerCase().includes(pattern.toLowerCase());
    if (mode === 'wildcard') pattern = '^' + Array.from(pattern, c => c === '*' ? '.*' : c === '?' ? '.' : c.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('') + '$';
    else if (mode !== 'regex') throw Error('Unknown matching mode.');
    const re = new RegExp(pattern, 'i');
    return value => re.test(String(value));
  }
  function validateRules(rules) {
    if (!Array.isArray(rules)) throw Error('Invalid rules');
    return rules.map(r => {
      if (!r || typeof r.target !== 'string' || !r.target.trim() || typeof r.enabled !== 'boolean') throw Error('Invalid rule');
      matcher(r.mode, r.pattern);
      return {mode:r.mode, pattern:r.pattern, target:r.target.trim(), enabled:r.enabled};
    });
  }
  function candidates(row) { return [row.device, row.type, row.uploadName, row.unit?.label].filter(Boolean); }
  function matchingKeys(rows, mode, pattern) {
    const match = matcher(mode, pattern);
    return new Set(rows.filter(r => candidates(r).some(match)).map(key));
  }
  function resolveRules(rows, aliases, rules) {
    const targets = new Map(), blocked = new Set(), conflicts = new Set(), resolved = new Map(aliases);
    for (const r of rows) if ([key(r), r.device, r.type, r.uploadName].some(k => aliases.has(k))) blocked.add(key(r));
    for (const rule of rules) if (rule.enabled) for (const k of matchingKeys(rows, rule.mode, rule.pattern)) {
      if (blocked.has(k)) continue;
      if (!targets.has(k)) targets.set(k, new Set());
      targets.get(k).add(rule.target);
    }
    for (const [k, names] of targets) {
      if (names.size === 1) resolved.set(k, [...names][0]);
      else conflicts.add(k);
    }
    return {aliases:resolved, conflicts};
  }
  return { detect, identify, key, label, unitLabel, matcher, validateRules, matchingKeys, resolveRules };
})();

if (typeof module !== 'undefined') module.exports = WarScopeDevices;
