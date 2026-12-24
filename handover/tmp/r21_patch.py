"""Make the request helper of tests/test_error_response_hygiene.py send once more when the pooled connection was the closed one."""
import sys
from pathlib import Path

path = Path(sys.argv[1]) / "tests" / "test_error_response_hygiene.py"
text = open(path, encoding="utf-8", newline="").read()
eol = "\r\n" if "\r\n" in text else "\n"
text = text.replace("\r\n", "\n")


def swap(old, new):
    global text
    assert text.count(old) == 1, (old[:60], text.count(old))
    text = text.replace(old, new)


swap('''def post_failing(client, url, headers, payload):
    """None when the real server of the lab closed the connection instead of answering (AD-53): a closed connection reveals nothing."""
    try:
        return client.post(url, headers=headers, json=payload)
    except httpx.ReadError:
        return None
''', '''def request(client, method, url, **kwargs):
    """None when the real server of the lab closed the connection instead of answering (AD-53): a closed connection reveals nothing.
    The closed connection may be the pooled one the next request starts on, so that request is sent once more."""
    for attempt in (1, 2):
        try:
            return client.request(method, url, **kwargs)
        except httpx.ReadError:
            if attempt == 2:
                return None
''')
swap('''            response = post_failing(quiet, bases[actor["id"]] + "/" + route, actor["headers"], payload(actor))''',
     '''            response = request(quiet, "POST", bases[actor["id"]] + "/" + route, headers=actor["headers"], json=payload(actor))''')
swap('''    listing = quiet.get(bases[owner["id"]] + "/" + route, headers=owner["headers"])
    assert listing.status_code == 200 and name not in listing.text''',
     '''    listing = request(quiet, "GET", bases[owner["id"]] + "/" + route, headers=owner["headers"])
    assert listing is not None and listing.status_code == 200 and name not in listing.text''')
open(path, "w", encoding="utf-8", newline="").write(text.replace("\n", eol))
print("patched")
