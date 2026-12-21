## MODIFIED Requirements

### Requirement: Unchanged shots reuse verified frames

`render` SHALL reuse the complete output-frame set of a shot only when its effective visual inputs and global output-frame positions are unchanged and its cached frame set is complete and verified. It SHALL capture invalidated shot sets again. The cache unit is the **whole shot**, including its incoming transition; no promise is made to reuse only a transition's unaffected suffix. A local edit SHALL NOT invalidate an unrelated shot merely because both shots share the movie or because unused picture/media metadata changed. Changes to common viewer/model/renderer/stage/chrome inputs SHALL invalidate every affected shot, even if that means the whole film. The stage bundle a film is drawn with, the runtime and the project's stage modules together, SHALL be a common input.

#### Scenario: Correct one shot with a following join
- **WHEN** a movie changes only the camera or title of its middle shot, followed by a shot with an incoming transition
- **THEN** the edited middle shot and the complete following shot are captured again, other independently unchanged shots reuse their verified frames, and the manifest reports those counts by shot.

#### Scenario: Change an unused or unrelated picture
- **WHEN** the bytes of a picture used only by one shot change, or an unused picture declaration changes
- **THEN** only shots whose own or outgoing-transition pictures reach those bytes recapture; a wholly unused picture declaration causes no PNG recapture, though current validation and release metadata still update.

#### Scenario: Change a common film input
- **WHEN** the viewer bundle, model export asset, renderer/page behavior, stage bundle, effective film-wide chrome, output geometry/FPS, or film duration changes
- **THEN** no shot is reused under an old common input. Film duration remains a common input even though no film-wide drawn element now depends on it: this is a deliberately conservative choice, and a duration change recaptures every shot.

#### Scenario: Change the template
- **WHEN** only Leonardo's `stage.tsx` changes between two renders of *Cut and Advance*
- **THEN** every shot is captured again, and the manifest records the new stage bundle's hash.

### Requirement: Global timing and joins determine cache identity

The shot reuse decision SHALL reflect the exact ordered global output frames `n/fps` assigned to that shot and the visible result of each corresponding timeline request, including any outgoing continuation during an incoming transition. It MUST NOT treat unchanged shot-local times, as the document writes them, or locally rounded frame numbers as sufficient proof of reuse. A changed incoming transition SHALL invalidate its incoming shot; a changed outgoing shot SHALL invalidate a following incoming shot when that transition shows it. An ordinary cut SHALL NOT create an outgoing-frame dependency.

#### Scenario: Fractional boundary on the global grid
- **WHEN** a shot begins between output-frame instants and its start or cue timing is edited
- **THEN** reuse is decided from the actual global indices and instants that are filmed, and the incremental frames exactly match a fresh render at each index.

#### Scenario: Outgoing picture continues into the next shot
- **WHEN** an outgoing model, title, source panel or clip changes and the next shot's transition still shows it past its nominal end
- **THEN** the next shot is recaptured as one unit and its transition frames show the edited outgoing state at the same film instants as a fresh render.
