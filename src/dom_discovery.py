"""Conservative, DOM-derived candidates for semantic locator recovery.

Only supported interactive elements are considered. Names are derived from
DOM attributes/labels; this is not a complete accessibility-tree implementation.
"""

DISCOVERY_SCRIPT = r"""() => {
  const supported = 'button, a[href], input:not([type=hidden]), select, textarea, [role="button"], [role="link"], [role="textbox"], [role="checkbox"], [role="radio"]';
  const allowed = new Set(['button','link','textbox','checkbox','radio','combobox']);
  const cssPath = (element) => {
    if (element.id && document.querySelectorAll('#' + CSS.escape(element.id)).length === 1) return '#' + CSS.escape(element.id);
    const parts = [];
    for (let el = element; el && el.nodeType === 1; el = el.parentElement) {
      const tag = el.tagName.toLowerCase();
      const parent = el.parentElement;
      if (!parent) { parts.unshift(tag); break; }
      const siblings = Array.from(parent.children).filter(x => x.tagName === el.tagName);
      const index = siblings.indexOf(el) + 1;
      parts.unshift(`${tag}:nth-of-type(${index})`);
    }
    return parts.join(' > ');
  };
  const implicitRole = (el) => {
    const tag = el.tagName.toLowerCase();
    if (tag === 'button') return 'button';
    if (tag === 'a' && el.hasAttribute('href')) return 'link';
    if (tag === 'textarea') return 'textbox';
    if (tag === 'select') return 'combobox';
    if (tag === 'input') {
      const type = (el.getAttribute('type') || 'text').toLowerCase();
      if (type === 'checkbox' || type === 'radio') return type;
      if (['button','submit','reset'].includes(type)) return 'button';
      if (['text','search','email','password','tel','url','number'].includes(type)) return 'textbox';
    }
    return '';
  };
  const accessibleName = (el) => {
    const labelledBy = (el.getAttribute('aria-labelledby') || '').trim().split(/\s+/).filter(Boolean);
    if (labelledBy.length) {
      const labels = labelledBy.map(id => document.getElementById(id));
      if (labels.some(x => !x)) return '';
      return labels.map(x => x.textContent || '').join(' ').trim();
    }
    const aria = el.getAttribute('aria-label');
    if (aria !== null) return aria.trim();
    if (el.labels && el.labels.length) return Array.from(el.labels).map(x => x.textContent || '').join(' ').trim();
    const alt = el.getAttribute('alt');
    if (alt) return alt.trim();
    const type = (el.getAttribute('type') || '').toLowerCase();
    if (['button','submit','reset'].includes(type)) return (el.value || '').trim();
    if (['button','link'].includes(el.getAttribute('role') || implicitRole(el))) return (el.innerText || el.textContent || '').trim();
    return '';
  };
  const result = [];
  for (const el of document.querySelectorAll(supported)) {
    if (result.length >= 300) break;
    const role = (el.getAttribute('role') || implicitRole(el)).toLowerCase();
    if (!allowed.has(role)) continue;
    const style = window.getComputedStyle(el);
    const rect = el.getBoundingClientRect();
    const visible = style.display !== 'none' && style.visibility !== 'hidden' && style.visibility !== 'collapse' && rect.width > 0 && rect.height > 0 && !el.closest('[hidden], [inert], [aria-hidden="true"]');
    const enabled = !el.matches(':disabled') && el.getAttribute('aria-disabled') !== 'true' && !el.closest('[inert]');
    result.push({ selector: cssPath(el), role, name: accessibleName(el), text: (el.innerText || el.textContent || '').trim(), visible: !!visible, enabled: !!enabled });
  }
  return result;
}"""


def discover_candidates(page):
    """Return candidate metadata read from the live top-level document."""
    candidates = page.evaluate(DISCOVERY_SCRIPT)
    if not isinstance(candidates, list):
        raise RuntimeError("DOM discovery failed: Unexpected browser result.")
    return candidates
