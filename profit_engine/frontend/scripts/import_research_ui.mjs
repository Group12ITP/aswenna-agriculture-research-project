// One-time import. The friend's original source and Git repository stay intact.
import fs from 'node:fs';
import path from 'node:path';
import postcss from 'postcss';
const source = path.resolve(import.meta.dirname, '../../../research model/mern/frontend/src');
const destination = path.resolve(import.meta.dirname, '../src/features/research');
for (const directory of ['api', 'components', 'config', 'hooks', 'i18n', 'pages', 'utils']) {
  for (const file of fs.readdirSync(path.join(source, directory), { recursive: true })) {
    const input = path.join(source, directory, file);
    if (!fs.statSync(input).isFile() || file === 'Layout.jsx' || file === 'LanguageContext.jsx') continue;
    const output = path.join(destination, directory, file);
    if (fs.existsSync(output)) throw new Error('Will not overwrite imported edits: ' + output);
    fs.mkdirSync(path.dirname(output), { recursive: true });
    let content = fs.readFileSync(input, 'utf8');
    content = content.replace("from 'react-router-dom'", "from '../navigation'");
    if (directory === 'api') content = content.replace(
      "(import.meta.env.VITE_API_URL || 'http://localhost:5000/api')",
      "'/api/research'");
    fs.writeFileSync(output, content);
  }
}
const css = postcss.parse(fs.readFileSync(path.join(source, 'styles/main.css'), 'utf8'));
const keyframes = new Map();
css.walkAtRules(/keyframes$/, rule => {
  keyframes.set(rule.params, 'research-' + rule.params);
  rule.params = 'research-' + rule.params;
});
css.walkRules(rule => {
  if (/keyframes$/.test(rule.parent.name || '')) return;
  rule.selectors = rule.selectors.map(selector => {
    if (selector === ':root' || selector === 'body') return '.research-workspace';
    if (selector === '[lang="si"] body') return '.research-workspace[lang="si"]';
    return '.research-workspace ' + selector;
  });
});
css.walkDecls(/animation/, declaration => {
  for (const [name, replacement] of keyframes)
    declaration.value = declaration.value.replace(new RegExp('\\b' + name + '\\b', 'g'), replacement);
});
fs.mkdirSync(destination, { recursive: true });
fs.writeFileSync(path.join(destination, 'research-scoped.css'), css.toString());
console.log('Imported feature pages, scoped styles and original English/Sinhala copy.');
