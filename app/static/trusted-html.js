// The only gate through which text becomes markup (Trusted Types). It lets plain layout through and refuses anything that could
// run or load something, so a value that somebody forgot to escape cannot become code. Browsers without Trusted Types skip it.
(() => {
  if (!window.trustedTypes) return;
  const PLAIN = new Set(('a article button dd div dl dt fieldset form h2 h3 h4 h5 h6 input label legend li ol option optgroup p progress section select ' +
    'small span strong table tbody td textarea th thead tr ul').split(' '));
  const TAG = /<\/?([a-z][a-z0-9]*)((?:\s+[a-z][a-z0-9-]*(?:="[^"<>]*")?)*)\s*>/g;
  const LINKS = new Set(['href','action','formaction']);
  const harmless = ([,name,value = '']) => !/^on|^style$|^src/.test(name) && (!LINKS.has(name) || /^(#|\/([\w-]|$))/.test(value));
  // Escaped text holds no "<", so whatever is left after the plain tags is not ours.
  const rest = text => text.replace(TAG, (tag,name,attributes) =>
    PLAIN.has(name) && [...attributes.matchAll(/([a-z][a-z0-9-]*)(?:="([^"]*)")?/g)].every(harmless) ? '' : '<');
  trustedTypes.createPolicy('default', {createHTML(text, type, sink) {
    // The document of a preview frame: it runs sandboxed, under the policy of this page and its own.
    if (sink.startsWith('HTMLIFrameElement ')) return text;
    return rest(text).includes('<') ? null : text;
  }});
})();
