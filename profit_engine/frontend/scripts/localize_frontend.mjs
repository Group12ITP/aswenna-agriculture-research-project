/** Source codemod + catalog audit. Translate display text, never stored values. */
import fs from 'node:fs';
import path from 'node:path';
import { parse } from '@babel/parser';

const root = path.resolve(import.meta.dirname, '../src');
const write = process.argv.includes('--write');
const catalog = new Map();
const attrs = new Set(['title', 'label', 'subtitle', 'description', 'placeholder', 'alt', 'aria-label', 'aria-description', 'aria-valuetext', 'helperText', 'emptyMessage']);
const copyKeys = new Set(['title', 'label', 'subtitle', 'description', 'desc', 'hint', 'text', 'name', 'fullName', 'shortTitle', 'shortName', 'whyThisMatters', 'message', 'note', 'reason', 'heading', 'placeholder', 'subtext', 'tagline', 'subtagline']);
const chartNames = new Set(['Line', 'Bar', 'Area', 'Pie', 'Scatter', 'XAxis', 'YAxis', 'Legend', 'Radar']);
const human = value => /[A-Za-z]{2}/.test(value) && !/^https?:|^\/|^\.\.\/|^#[\da-f]+$|^[\w.-]+\.(png|jpg|webp|svg|glb|mp4)$/i.test(value) && !/^[a-z0-9]+(?:_[a-z0-9]+)+$/i.test(value);
const normalize = value => value.replace(/\s+/g, ' ').trim();
function add(value, file, line) {
  const key = normalize(value);
  if (!key || !human(key)) return;
  if (!catalog.has(key)) catalog.set(key, []);
  const places = catalog.get(key);
  if (places.length < 4) places.push(`${file}:${line || 1}`);
}
function walk(node, visit, ancestors = []) {
  if (!node || typeof node !== 'object' || !node.type) return;
  visit(node, ancestors);
  for (const [key, value] of Object.entries(node)) {
    if (['loc', 'extra', 'comments', 'tokens'].includes(key)) continue;
    if (Array.isArray(value)) value.forEach(child => walk(child, visit, [...ancestors, node]));
    else if (value?.type) walk(value, visit, [...ancestors, node]);
  }
}
function expressionCopy(node, file) {
  if (!node) return;
  if (node.type === 'CallExpression' && node.callee.name === '__uiTranslate') { expressionCopy(node.arguments[0], file); return; }
  if (node.type === 'StringLiteral') add(node.value, file, node.loc.start.line);
  if (node.type === 'TemplateLiteral') add(node.quasis.map((q, i) => q.value.cooked + (i < node.expressions.length ? `{${i}}` : '')).join(''), file, node.loc.start.line);
  if (node.type === 'ConditionalExpression') { expressionCopy(node.consequent, file); expressionCopy(node.alternate, file); }
  if (node.type === 'LogicalExpression') expressionCopy(node.right, file);
}
const changed = [];
for (const relative of fs.readdirSync(root, { recursive: true }).filter(file => /\.(jsx|js)$/.test(file) && !/[\\/](?:__tests__|i18n)[\\/]/.test('/' + file) && !/\.test\./.test(file))) {
  const file = path.join(root, relative);
  let source = fs.readFileSync(file, 'utf8');
  const ast = parse(source, { sourceType: 'module', plugins: ['jsx'] });
  const edits = [], components = new Set();
  const translated = source.includes('__uiTranslate');
  walk(ast, (node, ancestors) => {
    const parent = ancestors.at(-1);
    if (node.type === 'TemplateLiteral' && !(parent?.type === 'JSXAttribute' && ['className', 'style', 'src', 'href', 'id', 'key', 'value', 'type', 'name'].includes(parent.name.name))) expressionCopy(node, relative);
    if (node.type === 'StringLiteral' && /\s/.test(node.value) && human(node.value) &&
        !(parent?.type === 'JSXAttribute' && ['className', 'style', 'src', 'href', 'id', 'key', 'value', 'type', 'name'].includes(parent.name.name)) &&
        !['ImportDeclaration', 'ExportNamedDeclaration'].includes(parent?.type)) add(node.value, relative, node.loc.start.line);
    if (node.type === 'CallExpression' && (
      (node.callee.type === 'Identifier' && ['alert', 'confirm', 'prompt'].includes(node.callee.name)) ||
      (node.callee.type === 'MemberExpression' && node.callee.object.name === 'window' && ['alert', 'confirm', 'prompt'].includes(node.callee.property.name))
    ) && node.arguments[0]) {
      const argument = node.arguments[0];
      expressionCopy(argument, relative);
      if (!(argument.type === 'CallExpression' && argument.callee.name === '__uiTranslate')) {
        edits.push([argument.start, argument.start, '__uiTranslate(']);
        edits.push([argument.end, argument.end, ')']);
      }
    }
    if (node.type === 'CallExpression' && ['setError', 'setNotice'].includes(node.callee.name)) expressionCopy(node.arguments[0], relative);
    if (node.type === 'ObjectProperty' && copyKeys.has(node.key.name || node.key.value)) expressionCopy(node.value, relative);
    if (node.type === 'JSXText' && normalize(node.value)) {
      add(node.value, relative, node.loc.start.line);
      if (!translated) edits.push([node.start, node.end, `{__uiTranslate(${JSON.stringify(node.value.replace(/\s+/g, ' '))})}`]);
    }
    if (node.type === 'JSXExpressionContainer' && parent?.type !== 'JSXAttribute' && node.expression.type !== 'JSXEmptyExpression') {
      expressionCopy(node.expression, relative);
      if (!translated) { edits.push([node.expression.start, node.expression.start, '__uiTranslate(']); edits.push([node.expression.end, node.expression.end, ')']); }
    }
    if (node.type === 'JSXAttribute' && node.value && (attrs.has(node.name.name) || (node.name.name === 'name' && chartNames.has(parent?.name?.name)))) {
      const expr = node.value.type === 'JSXExpressionContainer' ? node.value.expression : node.value;
      expressionCopy(expr, relative);
      if (!translated) {
        if (node.value.type === 'StringLiteral') edits.push([node.value.start, node.value.end, `{__uiTranslate(${JSON.stringify(node.value.value)})}`]);
        else { edits.push([expr.start, expr.start, '__uiTranslate(']); edits.push([expr.end, expr.end, ')']); }
      }
    }
    if (node.type === 'JSXElement') {
      for (let i = ancestors.length - 1; i >= 0; i--) {
        const owner = ancestors[i];
        if (['FunctionDeclaration', 'FunctionExpression', 'ArrowFunctionExpression'].includes(owner.type)) {
          const ownerParent = ancestors[i - 1];
          const ownerName = owner.id?.name || (ownerParent?.type === 'VariableDeclarator' ? ownerParent.id?.name : '');
          if (/^[A-Z]/.test(ownerName) && owner.body.type === 'BlockStatement') components.add(owner.body.start + 1);
        }
      }
    }
  });
  if (write && edits.length) {
    if (!translated) for (const position of components) edits.push([position, position, '\n  __useUiLocale();']);
    // Higher start first; closing insertions at shared edges precede opening ones.
    edits.sort((a, b) => b[0] - a[0] || b[1] - a[1]);
    for (const [start, end, replacement] of edits) source = source.slice(0, start) + replacement + source.slice(end);
    let importPath = path.relative(path.dirname(file), path.join(root, 'i18n/locale')).replaceAll('\\', '/');
    if (!importPath.startsWith('.')) importPath = './' + importPath;
    if (!translated) source = `import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '${importPath}';\n` + source;
    fs.writeFileSync(file, source);
    changed.push(relative);
  }
}
// Calendar/data passages are cataloged separately; only render-time text changes.
for (const relative of fs.readdirSync(path.join(root, 'data'), { recursive: true }).filter(file => file.endsWith('.json') && !file.includes('geo'))) {
  const data = JSON.parse(fs.readFileSync(path.join(root, 'data', relative), 'utf8'));
  const scan = value => {
    if (typeof value === 'string') add(value, 'data/' + relative, 1);
    else if (Array.isArray(value)) value.forEach(scan);
    else if (value && typeof value === 'object') Object.values(value).forEach(scan);
  };
  scan(data);
}
fs.mkdirSync(path.join(root, 'i18n'), { recursive: true });
const sorted = Object.fromEntries([...catalog].sort(([a], [b]) => a.localeCompare(b)));
fs.writeFileSync(path.join(root, 'i18n/source-catalog.json'), JSON.stringify(sorted, null, 2) + '\n');
console.log(JSON.stringify({ strings: catalog.size, sourceFilesChanged: changed.length, changed }, null, 2));
