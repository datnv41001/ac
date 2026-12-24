"""Wait only for animations that are still running or pending (r64)."""
import sys
from pathlib import Path
path = Path(sys.argv[1]); text = path.read_bytes().decode("utf-8")
pairs = (
    ('''                    page.wait_for_function("() => !document.getAnimations().length", timeout=5000)
''', '''                    page.wait_for_function("() => !document.getAnimations().some(a => a.playState !== 'finished')", timeout=5000)
'''),
    ('''                    left = page.evaluate("""() => document.getAnimations().map(''', '''                    left = page.evaluate("""() => document.getAnimations().filter(a => a.playState !== 'finished').map('''),
    ('''                        # Reduced motion shortens every transition to a hundredth of a millisecond; a style read before it ends
                        # still shows the theme that was just left, so the reading waits for the last transition to finish.
''', '''                        # Reduced motion shortens every transition to a hundredth of a millisecond; a style read before it ends
                        # still shows the theme that was just left, so the reading waits for every transition to finish. A headless
                        # page draws no frame while it waits, so finished transitions may stay listed; they are not motion.
'''),
)
for old, new in pairs:
    assert text.count(old) == 1, (old[:70], text.count(old))
    text = text.replace(old, new)
path.write_bytes(text.encode("utf-8")); print("fixed")
