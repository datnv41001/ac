"""Rewrite the journey so one page is open at a time: each step signs in again and closes its page (r64)."""
import sys
from pathlib import Path

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
def swap(old, new, count=1):
    global text
    assert text.count(old) == count, (old, text.count(old))
    text = text.replace(old, new)

swap('''            manager = open_support(owner)
            expect(manager.locator("#support-list article")).to_have_count(2)
            card = incident(manager)
            card.get_by_label("Giao cho (mã thành viên nội bộ)").fill(fixer["id"])
            started = monotonic()
            card.get_by_role("button", name="Giao owner").press("Enter")
            expect(card).to_contain_text("Owner: " + fixer["id"][:8])
            timing["steps"]["owner_to_list_ms"] = round((monotonic() - started) * 1000)
            expect(card.get_by_role("button", name="Giao owner")).to_be_focused()

            worker = open_support(fixer)
''', '''            manager = open_support(owner)
            expect(manager.locator("#support-list article")).to_have_count(2)
            card = incident(manager)
            card.get_by_label("Giao cho (mã thành viên nội bộ)").fill(fixer["id"])
            started = monotonic()
            card.get_by_role("button", name="Giao owner").press("Enter")
            expect(card).to_contain_text("Owner: " + fixer["id"][:8])
            timing["steps"]["owner_to_list_ms"] = round((monotonic() - started) * 1000)
            expect(card.get_by_role("button", name="Giao owner")).to_be_focused()

            worker = open_support(fixer)
''')
swap('''            audit(reporter, card, "reported", HISTORY[:1])

''', '''            audit(reporter, card, "reported", HISTORY[:1])
            reporter.close()

''')
swap('''            expect(card.get_by_role("button", name="Giao owner")).to_be_focused()

            worker = open_support(fixer)
''', '''            expect(card.get_by_role("button", name="Giao owner")).to_be_focused()
            manager.close()

            worker = open_support(fixer)
''')
swap('''            audit(worker, card, "waiting", HISTORY[:4])

            reporter.reload()
            sign_in(reporter, alice)
            card = incident(reporter)
''', '''            audit(worker, card, "waiting", HISTORY[:4])
            worker.close()

            reporter = open_support(alice)
            card = incident(reporter)
''')
swap('''            expect(card.get_by_role("button")).to_have_count(0)

            worker.reload()
            sign_in(worker, fixer)
            card = incident(worker)
''', '''            expect(card.get_by_role("button")).to_have_count(0)
            reporter.close()

            worker = open_support(fixer)
            card = incident(worker)
''')
swap('''            audit(worker, card, "resolved", HISTORY)

            reporter.reload()
            sign_in(reporter, alice)
            expect(reporter.locator("#support-list article")).to_have_count(1)
''', '''            audit(worker, card, "resolved", HISTORY)
            worker.close()

            reporter = open_support(alice)
            expect(reporter.locator("#support-list article")).to_have_count(1)
''')
swap('''            timing["browser"] = browser.version
''', '''            timing["browser"] = browser.version
            reporter.close()
''')
path.write_text(text, encoding="utf-8", newline="\n")
print("rewritten; reload/sign_in left:", text.count(".reload()"), text.count("sign_in(reporter"), text.count("sign_in(worker"))
