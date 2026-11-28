/* Minimal runtime for the approved design: {{ hole }} bindings, <sc-for>, <sc-if>, and DOM patching.
   The design markup is the same as the mockup; only the data now comes from the Python server. */
class DCLogic {
  constructor(props) { this.props = props || {}; this.state = {}; this._queued = false; this._root = null; this._tpl = null; }
  setState(patch) {
    Object.assign(this.state, typeof patch === 'function' ? patch(this.state) : patch);
    if (!this._queued) { this._queued = true; queueMicrotask(() => { this._queued = false; this.render(); }); }
  }
  mount(root, templateEl) { this._root = root; this._tpl = templateEl; this.render(); }
  render() {
    if (!this._root) return;
    const vals = this.renderVals();
    const holder = document.createElement('div');
    expand(this._tpl.content, vals, holder);
    patchChildren(this._root, holder);
  }
}

const HOLE = /\{\{\s*([\w$.]+)\s*\}\}/g;
function lookup(path, scope) {
  let v = scope;
  for (const part of path.split('.')) { if (v === undefined || v === null) return undefined; v = v[part]; }
  return v;
}
function fill(text, scope) {
  return text.replace(HOLE, (_, p) => { const v = lookup(p, scope); return v === undefined || v === null ? '' : String(v); });
}
function single(text) { const m = text.trim().match(/^\{\{\s*([\w$.]+)\s*\}\}$/); return m ? m[1] : null; }

function expand(srcParent, scope, outParent) {
  for (const node of Array.from(srcParent.childNodes)) {
    if (node.nodeType === 3) { outParent.appendChild(document.createTextNode(fill(node.nodeValue, scope))); continue; }
    if (node.nodeType !== 1) continue;
    const tag = node.localName;
    if (tag === 'sc-for') {
      const list = lookup(single(node.getAttribute('list')) || '', scope) || [];
      const as = node.getAttribute('as') || 'item';
      list.forEach((item, i) => { const child = Object.create(scope); child[as] = item; child.$index = i; expand(node, child, outParent); });
      continue;
    }
    if (tag === 'sc-if') {
      const v = lookup(single(node.getAttribute('value')) || '', scope);
      if (v) expand(node, scope, outParent);
      continue;
    }
    const el = document.createElementNS(node.namespaceURI, node.localName);
    for (const attr of Array.from(node.attributes)) {
      const name = attr.name;
      if (name.startsWith('hint-')) continue;
      const hole = single(attr.value);
      if (name === 'onclick' && hole) { const fn = lookup(hole, scope); if (typeof fn === 'function') el.__click = fn; continue; }
      if (hole) {
        const v = lookup(hole, scope);
        if (v === true) el.setAttribute(name, '');
        else if (v === false || v === undefined || v === null) { /* omit */ }
        else el.setAttribute(name, String(v));
      } else el.setAttribute(name, fill(attr.value, scope));
    }
    expand(node, scope, el);
    outParent.appendChild(el);
  }
}

function patchChildren(oldP, newP) {
  const oldKids = Array.from(oldP.childNodes), newKids = Array.from(newP.childNodes);
  for (let i = 0; i < newKids.length; i++) {
    const n = newKids[i], o = oldKids[i];
    if (!o) { bind(n); oldP.appendChild(n); continue; }
    if (o.nodeType === n.nodeType && o.nodeName === n.nodeName) {
      if (n.nodeType === 3) { if (o.nodeValue !== n.nodeValue) o.nodeValue = n.nodeValue; continue; }
      for (const a of Array.from(o.attributes)) if (!n.hasAttribute(a.name)) o.removeAttribute(a.name);
      for (const a of Array.from(n.attributes)) if (o.getAttribute(a.name) !== a.value) o.setAttribute(a.name, a.value);
      o.__click = n.__click;
      patchChildren(o, n);
    } else { bind(n); oldP.replaceChild(n, o); }
  }
  for (let i = oldKids.length - 1; i >= newKids.length; i--) oldP.removeChild(oldKids[i]);
}
function bind(node) {
  if (node.nodeType !== 1) return;
  if (node.__click === undefined) node.__click = undefined;
  for (const c of Array.from(node.children)) bind(c);
}
/* one delegated click handler: finds the nearest element with a bound function */
document.addEventListener('click', (e) => {
  for (let el = e.target; el && el !== document; el = el.parentNode) {
    if (el.__click && !el.disabled) { el.__click(e); return; }
  }
});
