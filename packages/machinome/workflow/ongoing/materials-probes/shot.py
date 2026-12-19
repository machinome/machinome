import json, sys, time
from playwright.sync_api import sync_playwright
url, out = sys.argv[1], sys.argv[2]
with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
    page = b.new_page(viewport={"width": 1600, "height": 800})
    msgs = []
    page.on("console", lambda m: msgs.append(m.text))
    page.on("pageerror", lambda e: msgs.append("ERR " + str(e)))
    page.goto(url)
    page.wait_for_function("window.RESULT !== undefined", timeout=120000)
    print(json.dumps(page.evaluate("window.RESULT")))
    page.screenshot(path=out)
    print("\n".join(msgs[:8]))
    b.close()
