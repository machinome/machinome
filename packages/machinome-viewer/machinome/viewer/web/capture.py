# machinome-viewer - the browser viewer for machinome models
# Copyright (C) 2023-2026 Luis Henrique Cassis Fagundes
# SPDX-License-Identifier: GPL-2.0-or-later OR CERN-OHL-S-2.0+

"""Photograph a staged document through the viewer in a headless browser.

``machinome snapshot --viewer web`` has the web viewer stage the node it is
photographing in a directory -- a ``viewer.json`` beside the model files it
names (``stage.py``) -- and capture it, in the command's process;
``machinome viewer capture`` does the same with a directory it is handed.
This module
adds the viewer bundle and a mount page to it, serves it over a loopback
HTTP server, opens it in headless Chromium and screenshots the canvas with
the background left transparent.

Everything about the node lives in the staged document. The options that
come in from the command line describe the photograph only: its size, the
instant, and the camera.

The instant is elapsed seconds: the machine is loaded at rest, every input
and state at its default and its clock at zero, and run from rest to that
instant with the signals that are on by default and nothing sent, every
event on the way committed, before the picture is taken. Every still is
drawn on demand: the machine stands stopped from its load, the page lets
the instant pass with ``machine().run(seconds)``, and no frame loop runs.
A negative or non-finite instant, and a document of a version this viewer
does not read, are refused by name before any browser starts.
"""

import json
import math
import os
import shutil
import threading
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

from machinome.viewer.web.bundle import (
    BUNDLE_NAME, BundleStale, bundle_path, document_versions, has_bundle,
    missing_bundle_remedy,
)
from machinome.viewer.web.currency import ensure_current

PLAYWRIGHT_REMEDY = (
    "Install the browser viewer's capture with "
    "`pip install 'machinome-viewer[snapshot]'` and then download Chromium "
    "with `playwright install chromium`."
)

MOUNT_PAGE = 'index.html'
DOCUMENT = 'viewer.json'


class CaptureError(Exception):
    """The photograph could not be taken; the message names why."""


class _QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def mount_options(view=None, up=None, fov=None):
    """The options the mount page hands to the viewer.

    ``view`` is ``(eye, target)``, each a three-tuple; ``up`` a three-tuple;
    ``fov`` degrees. Absent camera options leave the viewer to frame the
    whole model itself.

    Every still is mounted on demand: no frame loop runs, and the machine
    stands stopped from its load until the page runs it to the instant.
    The on-screen chrome is suppressed: a photograph is of the model, and a
    control panel drawn over the canvas would be in the picture -- opaque
    pixels where the transparent background promises there are none.

    The PART affordance is suppressed with it: a still photograph is the
    last place a hover cursor or a highlight should be able to appear.
    This capture publishes no ``controls`` table at all (machinome
    ADR-112 §6), so it can never matter -- belt and braces.
    """
    options = {"renderMode": "on-demand",
               "driverControls": "none", "partControls": "none"}
    if view is not None:
        eye, target = view
        options["view"] = {"camera": list(eye), "target": list(target)}
    if up is not None:
        options["up"] = list(up)
    if fov is not None:
        options["fov"] = fov
    return options


class Capture:
    """One photograph of one staged document."""

    def __init__(self, staging):
        self.staging = staging

    def render(self, output, imgsize, options, time=0.0):
        """Photograph the staged document into ``output`` at ``time``
        elapsed seconds from rest.

        ``imgsize`` is ``(width, height)`` in pixels; ``options`` come from
        :func:`mount_options`.
        """
        self.assert_not_root()
        document = self.staged_document()
        self.assert_instant(time)
        self.assert_readable(document)
        # Every still is drawn on demand, without changing the caller's
        # options or repairing a malformed document.
        selected = dict(options)
        selected.update(renderMode='on-demand', driverControls='none',
                        partControls='none')
        self.add_viewer(selected, time=time)
        self.capture(output, imgsize)

    def staged_document(self):
        """The staged ``viewer.json``, or a refusal naming what is
        missing. Read before anything is copied or started."""
        path = os.path.join(self.staging, DOCUMENT)
        if not os.path.isfile(path):
            raise CaptureError(f"Staged document not found: {path}")
        try:
            with open(path) as handle:
                return json.load(handle)
        except ValueError as error:
            raise CaptureError(
                f"Staged document is not readable JSON: {path}: {error}"
            ) from error

    def assert_instant(self, time):
        """Refuse an instant that is not elapsed seconds from rest, before
        any browser starts."""
        if isinstance(time, (int, float)) and math.isfinite(time) and time >= 0:
            return
        raise CaptureError(
            f"--time is elapsed seconds from rest, a finite number not "
            f"below 0, got {time}; no browser was started and no image was "
            f"written.")

    def assert_readable(self, document):
        """Refuse a staged document of a version this viewer does not
        read, naming it, before any browser starts. A document that is not
        an object, or declares no version, is the loader's to refuse."""
        if not isinstance(document, dict):
            return
        version = document.get("version")
        versions = document_versions()
        if not isinstance(version, int) or version in versions:
            return
        read = ', '.join(str(one) for one in versions)
        raise CaptureError(
            f"the staged document declares version {version}, and this "
            f"viewer reads version {read} alone: export the model again. "
            f"No browser was started and no image was written.")

    def add_viewer(self, options, time=0.0):
        """Put the bundle and a mount page beside the staged document.

        The bundle is made current first (ADR-059). A capture photographs
        whatever it copies, with nobody at a browser to notice that an old
        bundle refused a correct document -- so a stale bundle that
        cannot be rebuilt fails here, writing no image, exactly as an
        absent one does.
        """
        if not has_bundle():
            raise CaptureError(missing_bundle_remedy())
        try:
            ensure_current()
        except BundleStale as error:
            raise CaptureError(str(error)) from error
        shutil.copy2(bundle_path(), os.path.join(self.staging, BUNDLE_NAME))
        self.write_mount_page(options, time)

    def write_mount_page(self, options, time=0.0):
        payload = json.dumps(options)
        # The stopped machine run from rest to the instant, as one run,
        # sending no signal; at rest no time passes.
        reach = f"viewer.machine().run({json.dumps(time)});" if time else ''
        page = f"""<!doctype html>
<html><head><meta charset="utf-8"><style>
html,body,#host{{margin:0;width:100%;height:100%;overflow:hidden;
background:transparent}}
canvas{{background:transparent}}
.machinome-fullscreen{{display:none!important}}
</style></head><body><div id="host"></div>
<script src="{BUNDLE_NAME}"></script><script>
MachinomeViewer.mount('#host', '{DOCUMENT}', {payload}).then((viewer) => {{
  {reach}
  requestAnimationFrame(() => requestAnimationFrame(() => {{
    // Layout can resize the canvas after mount. Draw its final public
    // view without changing the camera, the instant or the machine's bank.
    viewer.setView(viewer.view());
    // The bank this picture was taken at.
    document.body.dataset.state = JSON.stringify(viewer.machine().state());
    document.body.dataset.ready = '1';
  }}));
}}).catch((error) => {{ document.body.dataset.error = String(error); }});
</script></body></html>"""
        with open(os.path.join(self.staging, MOUNT_PAGE), "w") as output:
            output.write(page)

    @contextmanager
    def serve(self):
        handler = partial(_QuietHandler, directory=self.staging)
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_address[1]}"
        finally:
            server.shutdown()
            server.server_close()
            thread.join()

    def capture(self, output, imgsize):
        width, height = imgsize
        playwright = self.playwright()
        with self.serve() as base_url, playwright() as runtime:
            browser = self.launch(runtime.chromium)
            try:
                context = browser.new_context(
                    viewport={"width": width, "height": height},
                    device_scale_factor=1,
                )
                page = context.new_page()
                page.goto(f"{base_url}/{MOUNT_PAGE}")
                page.wait_for_function(
                    "document.body.dataset.ready || document.body.dataset.error"
                )
                error = page.locator("body").get_attribute("data-error")
                if error:
                    raise CaptureError(f"Browser viewer failed to mount: {error}")
                output_dir = os.path.dirname(os.path.abspath(output))
                os.makedirs(output_dir, exist_ok=True)
                # Clip a page screenshot to the canvas rather than
                # photographing the element: a large model keeps its canvas
                # moving after the mount resolves -- the viewer is still
                # framing it -- and Playwright's element screenshot waits for
                # the box to stop moving until it times out.
                canvas = page.locator("canvas").bounding_box()
                if canvas is None:
                    raise CaptureError("Browser viewer produced no canvas to photograph")
                page.screenshot(
                    path=output,
                    omit_background=True,
                    clip=canvas,
                    timeout=300_000,
                )
                context.close()
            finally:
                browser.close()

    def playwright(self):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError as error:
            raise CaptureError(PLAYWRIGHT_REMEDY) from error
        return sync_playwright

    def launch(self, browser_type):
        try:
            return browser_type.launch(
                args=[
                    "--use-gl=angle",
                    "--use-angle=swiftshader",
                    "--enable-unsafe-swiftshader",
                ]
            )
        except Exception as error:
            if "Executable doesn't exist" in str(error):
                raise CaptureError(PLAYWRIGHT_REMEDY) from error
            raise

    def assert_not_root(self):
        if hasattr(os, "geteuid") and os.geteuid() == 0:
            raise CaptureError(
                "The web viewer cannot run as root because Chromium cannot "
                "use its sandbox. Run the command as an unprivileged user."
            )
