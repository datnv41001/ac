"""Run the support desk journey once; at each contrast reading also read the style chain in the same task (debug only)."""
import json
import sys

sys.path.insert(0, "tests")
import browser_visual_checks  # noqa: E402
import pytest  # noqa: E402

original = browser_visual_checks.contrast
PROBE = """el => {
  const pick = node => { const s = getComputedStyle(node); return {tag: node.tagName.toLowerCase(), cls: String(node.className).slice(0, 30),
    bg: s.backgroundColor, image: s.backgroundImage.slice(0, 40), opacity: s.opacity, color: s.color,
    transition: s.transitionProperty + ' ' + s.transitionDuration}; };
  const summary = el.querySelector('summary');
  return {theme: document.documentElement.dataset.theme, dark_query: matchMedia('(prefers-color-scheme: dark)').matches,
          reduce: matchMedia('(prefers-reduced-motion: reduce)').matches, now: performance.now(),
          summary: pick(summary), article: pick(el),
          animations: summary.getAnimations({subtree:true}).concat(el.getAnimations({subtree:true})).map(a => a.transitionProperty + ':' + a.playState)};
}"""


def loud(page, selector, view):
    probe = page.locator(selector).evaluate(PROBE)
    result = original(page, selector, view)
    after = page.locator(selector).evaluate(PROBE)
    with open(sys.argv[1], "a", encoding="utf8") as handle:
        handle.write(json.dumps({"view": view, "failed": result["failed"], "unresolved": result["unresolved"], "before": probe,
                                 "after": after}, ensure_ascii=False) + "\n")
    return result


browser_visual_checks.contrast = loud
raise SystemExit(pytest.main(["-q", "-p", "no:cacheprovider", "--tb=line", "tests/browser_support_desk.py"]))
