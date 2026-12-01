// Tiny dependency-free helpers shared by the command line tools.

/**
 * Parse `--key value`, `--key=value`, boolean `--flag` and positional arguments.
 *
 * @param {string[]} argv            arguments (without node + script)
 * @param {object}   spec
 * @param {string[]} [spec.flags]    boolean options (no value)
 * @param {string[]} [spec.options]  options taking exactly one value
 * @param {string[]} [spec.multi]    options that may repeat; collected into arrays
 * @param {object}   [spec.alias]    short/alternative name -> canonical name
 * @returns {object} `{ _: positionals, [camelCaseName]: value }`
 */
export function parseArgs(argv, spec = {}) {
  const flags = new Set(spec.flags || []);
  const options = new Set(spec.options || []);
  const multi = new Set(spec.multi || []);
  const alias = spec.alias || {};
  const out = { _: [] };
  const camel = (s) => s.replace(/-([a-z0-9])/g, (_, c) => c.toUpperCase());
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--') { out._.push(...argv.slice(i + 1)); break; }
    if (!a.startsWith('--') || a === '--') {
      if (/^-[a-zA-Z]$/.test(a) && alias[a.slice(1)]) { argv[i] = '--' + alias[a.slice(1)]; i--; continue; }
      out._.push(a);
      continue;
    }
    let name = a.slice(2);
    let value;
    const eq = name.indexOf('=');
    if (eq >= 0) { value = name.slice(eq + 1); name = name.slice(0, eq); }
    if (alias[name]) name = alias[name];
    if (flags.has(name)) {
      out[camel(name)] = value === undefined ? true : !/^(0|false|no|off)$/i.test(value);
    } else if (options.has(name) || multi.has(name)) {
      if (value === undefined) {
        value = argv[++i];
        if (value === undefined) throw new UsageError(`option --${name} needs a value`);
      }
      if (multi.has(name)) (out[camel(name)] ||= []).push(value);
      else out[camel(name)] = value;
    } else {
      throw new UsageError(`unknown option --${name}`);
    }
  }
  return out;
}

/** Error type that makes the CLI print the usage text instead of a stack trace. */
export class UsageError extends Error {}

/**
 * Run an async main function with uniform error handling.
 * UsageError -> prints message + usage, exit code 2. Other errors -> exit code 3.
 */
export function runMain(main, usage) {
  main().then(
    (code) => { process.exitCode = typeof code === 'number' ? code : 0; },
    (err) => {
      if (err instanceof UsageError) {
        console.error(`error: ${err.message}\n\n${usage}`);
        process.exitCode = 2;
      } else {
        console.error(err && err.stack ? err.stack : String(err));
        process.exitCode = 3;
      }
    },
  );
}

/** Split a comma separated list, trimming blanks. */
export function csv(value) {
  if (value == null) return [];
  return String(value).split(',').map((s) => s.trim()).filter((s) => s.length > 0);
}

/** Format an integer with thousands separators. */
export function fmtInt(n) {
  return Number(n).toLocaleString('en-US');
}

/** Format a byte count as B / KB / MB. */
export function fmtBytes(n) {
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`;
  return `${(n / 1024 / 1024).toFixed(2)} MB`;
}

/** Format a number with a fixed number of decimals, trimming trailing zeros. */
export function fmtNum(n, digits = 3) {
  if (n == null || Number.isNaN(n)) return '-';
  return Number(n).toFixed(digits).replace(/\.?0+$/, '') || '0';
}

/** Render rows (arrays of cells) as an aligned text table. */
export function table(rows, { indent = '  ', align = [] } = {}) {
  if (!rows.length) return '';
  const widths = [];
  for (const r of rows) r.forEach((c, i) => { widths[i] = Math.max(widths[i] || 0, String(c).length); });
  return rows
    .map((r) => indent + r.map((c, i) => {
      const s = String(c);
      if (i === r.length - 1 && align[i] !== 'r') return s;
      return align[i] === 'r' ? s.padStart(widths[i]) : s.padEnd(widths[i]);
    }).join('  ').trimEnd())
    .join('\n');
}
