"""Documentation is a distributed, user-facing part of the viewer.

The viewer's pages are part of the Machinome manual (change `join-viewer`):
three how-to guides and the reference section `reference/viewer/`, built
with the manual from `packages/machinome/docs/`. The package keeps its
changelog and its working record; it carries no manual of its own.
"""

from pathlib import Path
import json
import re
import tomllib
from datetime import datetime

ROOT = Path(__file__).resolve().parents[1]
REPOSITORY = Path(__file__).resolve().parents[3]
MANUAL = REPOSITORY / 'packages' / 'machinome' / 'docs'
WIDGET = ROOT / 'machinome' / 'viewer' / 'web' / 'widget'
SEPARATE = 'machinome-viewer.readthedocs.io'

#: The viewer's pages of the manual.
PAGES = (
    'howto/browser-viewer.rst', 'howto/share-an-export.rst',
    'howto/embed-the-viewer.rst', 'reference/viewer/index.rst',
    'reference/viewer/mount.rst', 'reference/viewer/viewer-handle.rst',
    'reference/viewer/layouts.rst', 'reference/viewer/running.rst',
    'reference/viewer/clocked.rst', 'reference/viewer/cli.rst',
    'reference/viewer/compatibility.rst',
    'reference/viewer/troubleshooting.rst',
    'reference/viewer/app.rst', 'howto/give-a-model-its-app.rst',
)


def widget():
    return json.loads((WIDGET / 'package.json').read_text())


def conf_value(name):
    conf = (MANUAL / 'conf.py').read_text()
    return re.search(rf"^{name} = '([^']*)'", conf, flags=re.M)[1]


def flat(page):
    return ' '.join((MANUAL / page).read_text().split())


def test_the_pages_are_in_the_manual():
    for name in PAGES + ('howto/embed-the-viewer/embed.html',
                         'howto/embed-the-viewer/embed.js'):
        assert (MANUAL / name).is_file(), name
    for name in ('docs', '.readthedocs.yaml'):
        assert not (ROOT / name).exists(), name
    assert (ROOT / 'workflow/documentation.md').is_file()


def test_model_color_is_an_unreleased_source_capability():
    assert widget()['machinomeViewerApi'] == 33
    assert widget()['machinomeDocumentVersions'] == list(range(1, 15))
    entry = (ROOT / 'CHANGELOG.md').read_text().split('## Unreleased\n')[1].split('\n## ')[0]
    assert 'Viewer API 30' in entry
    assert 'document versions 1 through 14' in entry
    assert '{when, on, off}' in entry


def test_layers_are_an_unreleased_source_capability():
    # OpenSpec `show-only-a-layer`: the viewer's pages say what `show` takes,
    # the shared how-to exists, and the changelog names the API.
    assert widget()['machinomeViewerApi'] >= 32
    handle = flat('reference/viewer/viewer-handle.rst')
    for member in ('ViewerHandle.layers()', 'ViewerHandle.layer(key)',
                   'ViewerHandle.show(layer)'):
        assert member in handle, member
    assert 'a string' in handle and 'whole machine for ``null``' in handle
    assert 'layer: {key, label} | null' in handle
    assert 'layers, children' in handle
    assert '{bank, drawing}' in flat('reference/viewer/app.rst')
    assert 'outside the shown layer' in flat('reference/viewer/layouts.rst')
    assert 'API 32' in flat('reference/viewer/compatibility.rst')
    assert 'A layer is refused' in flat('reference/viewer/troubleshooting.rst')
    howto = flat('howto/show-a-layer.rst')
    assert howto.startswith('=') and '.. needs:: viewer' in howto
    assert 'show(null)' in howto and 'useLayers()' in howto
    assert 'howto/show-a-layer' in flat('index.rst')
    assert 'show-a-layer' in flat('howto/give-a-model-its-app.rst')
    entry = (ROOT / 'CHANGELOG.md').read_text().split('## Unreleased\n')[1].split('\n## ')[0]
    assert 'Viewer API 32' in ' '.join(entry.split())


def test_the_exported_layer_is_an_unreleased_source_capability():
    # OpenSpec `export-one-layer`: API 33 reads a document's top-level
    # `layer`; the pages that own the handle, the hook, the compatibility
    # facts and the refusals say so, and the changelog names the API.
    assert widget()['machinomeViewerApi'] == 33
    assert conf_value('source_viewer_api') == '33'
    assert 'ViewerHandle.exported()' in flat('reference/viewer/viewer-handle.rst')
    assert 'exported' in flat('reference/viewer/app.rst')
    assert 'API 33' in flat('reference/viewer/compatibility.rst')
    troubleshooting = flat('reference/viewer/troubleshooting.rst')
    assert '"layer" is not a key' in troubleshooting
    assert '"layer" names' in troubleshooting
    assert 'exported' in flat('howto/show-a-layer.rst')
    entry = (ROOT / 'CHANGELOG.md').read_text().split('## Unreleased\n')[1].split('\n## ')[0]
    assert 'Viewer API 33' in ' '.join(entry.split())


def test_docs_contains_no_development_records():
    assert (ROOT / 'workflow/adrs/README.md').is_file()
    assert not (ROOT / 'workflow/release-0.2.md').exists()
    assert (ROOT / 'workflow/release-0.7.md').is_file()
    assert (ROOT / 'workflow/release-0.8.md').is_file()


def test_the_manual_states_the_release():
    """The viewer's newest release is the set's, released with Machinome on
    the same day: nothing reader-facing says otherwise."""
    for page in [MANUAL / name for name in PAGES] + [ROOT / 'README.md']:
        text = page.read_text()
        assert 'unreleased' not in text.lower(), page
        assert 'not yet published' not in text.lower(), page
    changelog = (ROOT / 'CHANGELOG.md').read_text()
    sections = re.split(r'^## ', changelog, flags=re.M)
    # A change writes its changelog entry when it lands (the pilot's
    # ruling of 29 September 2026), under ONE `Unreleased` section above
    # the release; the release is the first section after it.
    release_sections = sections[1:]
    if release_sections[0].startswith('Unreleased'):
        release_sections = release_sections[1:]
    assert not any(one.startswith('Unreleased') for one in release_sections)
    current = ' '.join(release_sections[0].split())
    project = tomllib.loads((ROOT / 'pyproject.toml').read_text())['project']
    version = project['version']
    date = datetime.strptime(conf_value('release_date'), '%d %B %Y')
    assert current.startswith(f"{version} — {date.strftime('%-d %B %Y')}"), current[:40]
    assert 'unreleased' not in current.lower()
    assert f'Machinome {version}' in current
    assert 'viewer API 29' in current
    assert 'document versions 1 through 13' in current
    assert 'released-viewer-api' not in (MANUAL / 'conf.py').read_text()
    assert version == conf_value('viewer_version')


def test_release_facts_stay_separate_from_current_source_capability():
    assert conf_value('viewer_api') == '29'
    assert conf_value('document_versions') == '1 to 13'
    assert conf_value('source_viewer_api') == str(widget()['machinomeViewerApi'])
    assert conf_value('source_viewer_api') == '33'
    assert conf_value('source_document_versions') == '1 to 14'
    assert conf_value('viewer_version') == widget()['version']


def test_the_manifest_names_no_documentation_url_but_the_homepage():
    project = tomllib.loads((ROOT / 'pyproject.toml').read_text())['project']
    assert project['urls'] == {
        'Homepage': 'https://github.com/machinome/machinome'}
    assert 'docs' not in project.get('optional-dependencies', {})


def test_no_page_links_the_separate_manual():
    pages = [page for page in sorted(MANUAL.rglob('*.rst'))
             if '_build' not in page.relative_to(MANUAL).parts]
    for page in pages + [ROOT / 'README.md']:
        assert SEPARATE not in page.read_text(), page


def test_documentation_source_manifest():
    manifest = (ROOT / 'MANIFEST.in').read_text()
    assert '.readthedocs.yaml' not in manifest
    assert 'recursive-include docs' not in manifest
    assert 'prune tests/_shots' in manifest
    assert 'docs/release-0.2.md' not in manifest


def test_describe_example_matches_package_versions():
    reference = (MANUAL / 'reference/viewer/cli.rst').read_text()
    block = re.search(r'\.\. code-block:: json\n\n((?:   .*\n|\n)+)', reference)
    example = json.loads(block[1])
    project = tomllib.loads((ROOT / 'pyproject.toml').read_text())['project']
    assert example['version'] == project['version'] == widget()['version']
    assert example['apiVersion'] == int(conf_value('viewer_api'))
    assert example['documentVersions'] == list(range(1, 14))
    assert '/machinome/viewer/web/widget/' in example['path']


def test_full_screen_is_documented():
    """OpenSpec `go-fullscreen`: the manual names the key and the iframe
    permission, and the changelog records the capability in the section
    D11 chose -- the 0.7.0 record."""
    manual = (MANUAL / 'howto/browser-viewer.rst').read_text()
    assert 'full screen' in manual.lower()
    assert '**f**' in manual
    assert 'Escape' in manual
    embedding = (MANUAL / 'howto/embed-the-viewer.rst').read_text()
    assert 'allowfullscreen' in embedding
    layouts = (MANUAL / 'reference/viewer/layouts.rst').read_text()
    assert 'machinome-fullscreen' in layouts
    changelog = (ROOT / 'CHANGELOG.md').read_text()
    release = changelog.split('## 0.7.0 — 23 September 2026')[1].split('\n## ')[0]
    assert 'Full screen' in release
    assert '`f` key' in release or '`f`' in release
    assert 'allowfullscreen' in release


def test_profile_contact_is_documented_as_part_of_the_release():
    # Profile contact is in every source from API 26 on; the release
    # record below pins what 0.7.0 declared (OpenSpec
    # `track-a-part-on-screen`, D9).
    assert widget()['machinomeViewerApi'] >= 27
    assert 13 in widget()['machinomeDocumentVersions']
    compatibility = (MANUAL / 'reference/viewer/compatibility.rst').read_text()
    running = (MANUAL / 'reference/viewer/running.rst').read_text()
    changelog = (ROOT / 'CHANGELOG.md').read_text()
    assert 'baseline' not in (MANUAL / 'conf.py').read_text()
    assert 'API 27, the 0.7.0 release' in compatibility
    assert 'API 26 reads\nversion-13 finite convex-profile contact' in compatibility
    assert 'released-viewer-api' not in compatibility
    assert 'pointwise' in running.lower()
    assert 'continuous' in running.lower()
    release = changelog.split('## 0.7.0 — 23 September 2026')[1].split('\n## ')[0]
    assert 'profileOverlap' in release
    assert 'API 26 and\n  version 13 by finite profile contact' in release
    assert 'It declares viewer API 27' in ' '.join(release.split())


def test_film_annotations_are_documented_as_part_of_the_0_8_0_release():
    """OpenSpec `track-a-part-on-screen`, as released by `release-0-8-0`:
    API 28 arrives in 0.8.0, and the recorded 0.7.1 facts stay at API 27."""
    # 28 or later: `on-demand-clocked` declares 29 on top of it.
    assert widget()['machinomeViewerApi'] >= 28
    assert set(range(1, 14)) <= set(widget()['machinomeDocumentVersions'])
    compatibility = flat('reference/viewer/compatibility.rst')
    assert 'This release declares:' in compatibility
    assert '**Viewer API** |viewer_api|' in compatibility
    assert 'API 28 and API 29, the 0.8.0 release' in compatibility
    assert 'in no published release' not in compatibility
    assert 'API 28 adds' in compatibility
    index = flat('reference/viewer/index.rst')
    assert ('declares viewer API |viewer_api| and reads document versions '
            '|document_versions|') in index
    changelog = (ROOT / 'CHANGELOG.md').read_text()
    release = changelog.split('## 0.8.0 — 5 October 2026')[1].split('\n## ')[0]
    for member in ('partOnScreen(', 'project(', 'highlight(', 'setView('):
        assert member in release, member
    assert 'API 28' in release
    # The recorded 0.7.1 facts stay at API 27.
    released = changelog.split('## 0.7.1 — 27 September 2026')[1]
    assert 'API 28' not in released
    handle = (MANUAL / 'reference/viewer/viewer-handle.rst').read_text()
    assert '.. js:method:: ViewerHandle.partOnScreen(path)' in handle
    assert '.. js:method:: ViewerHandle.project(world)' in handle
    assert 'available since API 28' in handle
    assert '.. js:method:: ViewerHandle.highlight(paths, options)' in handle
    assert ':js:meth:`ViewerHandle.highlight`' in compatibility
    assert 'Return a detached snapshot ``{camera, target, up, fov}``' in handle
    assert 'optional ``fov``' in ' '.join(handle.split())
    mount = (MANUAL / 'reference/viewer/mount.rst').read_text()
    assert '.. js:attribute:: ViewInput.up' in mount
    assert '.. js:attribute:: ViewInput.fov' in mount
    for name in PAGES:
        text = (MANUAL / name).read_text().lower()
        for word in ('videomaker', 'revolutions', 'leonardo', ' film'):
            assert word not in text, (name, word)


def test_on_demand_clocked_capture_is_documented():
    """OpenSpec `on-demand-clocked`: API 29, released in 0.8.0; the
    manual states the on-demand rules for a clocked machine, and the
    0.8.0 changelog section records it."""
    assert widget()['machinomeViewerApi'] >= 29
    assert set(range(1, 14)) <= set(widget()['machinomeDocumentVersions'])
    mount = flat('reference/viewer/mount.rst')
    assert 'accepts a clocked machine' in mount
    assert 'refuses a running program' in mount
    assert 'no full-screen control' in mount
    clocked = flat('reference/viewer/clocked.rst')
    assert 'On-demand capture' in clocked
    assert 'setView(viewer.view())' in clocked
    assert "renderMode 'on-demand'" in clocked
    compatibility = flat('reference/viewer/compatibility.rst')
    assert 'API 29 adds' in compatibility
    changelog = (ROOT / 'CHANGELOG.md').read_text()
    release = changelog.split('## 0.8.0 — 5 October 2026')[1].split('\n## ')[0]
    flat_release = ' '.join(release.split())
    assert 'viewer API 29' in flat_release
    assert 'on-demand' in flat_release
    assert changelog.index('## 0.8.0') < changelog.index('## 0.7.1')


def test_a_models_app_is_documented():
    """OpenSpec `show-a-models-own-app`, the `user-documentation` delta: the
    helper's four names, the handle's notification, which mounts show an
    app, what a reader sees when it cannot be shown, where an app can be
    bundled, and the API that carries it."""
    app = flat('reference/viewer/app.rst')
    for name in ('Viewport', 'useMachine', 'usePlay', 'useViewer',
                 '@machinome/viewer/app'):
        assert name in app, name
    assert 'this model is not a clocked machine' in app
    assert 're-renders' in app
    mount = flat('reference/viewer/mount.rst')
    assert "model's own app" in mount and "'none'" in mount
    handle = flat('reference/viewer/viewer-handle.rst')
    assert 'ViewerHandle.onMachineChange(listener)' in handle
    clocked = flat('reference/viewer/clocked.rst')
    assert 'MachineHandle.drawing()' in clocked
    assert 'API 31' in flat('reference/viewer/compatibility.rst')
    assert "This model's app is not shown:" in flat(
        'reference/viewer/troubleshooting.rst')
    assert 'source checkout' in flat('reference/viewer/troubleshooting.rst')
    assert "model's own app" in flat('reference/viewer/layouts.rst')
    assert "model's own app" in flat('howto/browser-viewer.rst')
    assert "model's own app" in flat('howto/embed-the-viewer.rst')
    howto = flat('howto/give-a-model-its-app.rst')
    assert howto.startswith('=') and '.. needs:: viewer' in howto
    assert '<Viewport' in howto and 'useMachine()' in howto
    entry = (ROOT / 'CHANGELOG.md').read_text().split('## Unreleased\n')[1].split('\n## ')[0]
    assert 'viewer API 31' in ' '.join(entry.split())


def test_the_apps_hooks_are_documented():
    """OpenSpec `give-an-app-hooks-for-any-model`, the `user-documentation`
    delta: the helper's seven names, the posed hooks' refusals, the two
    answers of a play, `useMachine()` without the layers, and the pages that
    send a reader to each hook."""
    app = flat('reference/viewer/app.rst')
    for name in ('Viewport', 'useViewer', 'useMachine', 'usePlay',
                 'useLayers', 'usePose', 'usePlayer'):
        assert name in app, name
    assert "this model is not posed; usePose() reads a posed model's drivers" in app
    assert ("this model is not posed; usePlayer() plays a posed model's "
            'instructions') in app
    assert "'ended'" in app and "'stopped'" in app
    assert '{bank, drawing}' in app
    pages = [page for page in sorted(MANUAL.rglob('*.rst'))
             if '_build' not in page.relative_to(MANUAL).parts]
    for page in pages:
        assert '{bank, drawing, layers}' not in ' '.join(page.read_text().split()), page
    assert 'useLayers()' in flat('howto/show-a-layer.rst')
    howto = flat('howto/give-a-model-its-app.rst')
    assert 'usePose()' in howto and 'usePlayer()' in howto
    assert 'this model is not posed' in flat('reference/viewer/troubleshooting.rst')
    entry = (ROOT / 'CHANGELOG.md').read_text().split('## Unreleased\n')[1].split('\n## ')[0]
    assert 'useLayers()' in entry
