## MODIFIED Requirements

### Requirement: Workspace-area changes preserve live context
Changing among Model, Code, Agents, and Build SHALL preserve the mounted
conversation and its draft and scroll, every Monaco file model and buffer
state, the mounted functional viewer's camera and the machine it runs, the
Agents selection, filter, expanded records, and unapplied runtime draft, and
the Build piece selection and camera. A workspace-area change SHALL NOT
create another live-state connection or reload project conversation.

#### Scenario: The maker changes area while composing direction
- **WHEN** the maker types an unsent chat message and switches among Model, Code, Agents, and Build
- **THEN** the same composer draft and conversation scroll remain present

#### Scenario: The maker returns to the model
- **WHEN** the maker changes the model camera, works in another area, and returns to Model
- **THEN** the existing viewer shows the same camera and the same machine, which was not loaded again

#### Scenario: The maker returns to Agents
- **WHEN** the maker selects an agent, expands a tool result, works in another area, and returns to Agents
- **THEN** the same agent, filter, expanded result, and unapplied runtime draft remain present

#### Scenario: The maker returns to Build
- **WHEN** the maker selects and orbits a piece, works in another area, and returns to Build
- **THEN** Build retains the selected piece and its camera without reloading project conversation

### Requirement: Workspace-area changes preserve Agents context
Changing among Model, Code, and Agents SHALL preserve the mounted conversation
and its draft and scroll, every Monaco file model and buffer state, the mounted
functional viewer's camera and the machine it runs, and the Agents selection,
filter, expanded records, and unapplied runtime draft. A workspace-area change
SHALL NOT create another live-state connection or reload project conversation.

#### Scenario: The maker returns to Agents
- **WHEN** the maker selects an agent, expands a tool result, works in Model, and returns to Agents
- **THEN** the same agent, filter, expanded result, and unapplied runtime draft remain present
