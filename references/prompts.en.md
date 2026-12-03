# Usage examples

`$prototype-first-ui <mode>` stands for whatever invocation your agent supports;
plain requests work too because the skill routes by intent.

## Start or resume

```text
$prototype-first-ui
Run doctor and status, tell me what this repository can verify, and continue the
deliverable that is waiting for work.
```

## From an idea

```text
$prototype-first-ui shape
I want a tool for freelancers to track unpaid invoices. There is no interface
yet. Ask me only what changes the design, then give me a brief to confirm.
```

## Bring a product under a prototype

```text
$prototype-first-ui adopt
We have a shipped settings area and no prototype. Build a baseline that matches
production exactly, list what you could not reproduce, and map it to the routes
and files so future changes start in the prototype.
```

## Explore

```text
$prototype-first-ui explore
Explore three navigation and workspace structures for <product> using the
existing capabilities and design system. Name each direction and its axis
before building, and give me the tradeoffs without picking for me.
```

```text
$prototype-first-ui explore
Give me three takes on the hold-to-delete button, x3. Then riff on the one I
choose.
```

## Prototype

```text
$prototype-first-ui prototype
Prototype bulk rename for this file manager in designs/rename/: preview of the
changes, filename conflicts, progress, cancellation and errors. Present it for
review with state URLs.
```

```text
$prototype-first-ui prototype
Design the same onboarding flow for iOS and Android. Share our tokens, but
follow each platform's navigation, controls and back behavior, and list what an
HTML prototype cannot verify.
```

```text
$prototype-first-ui prototype
Design the output of our CLI's `deploy` command: progress, success, failure and
--json. It must read without color and in an 80-column terminal.
```

## Motion

```text
$prototype-first-ui prototype
Add motion to the checkout prototype. Tell me first what should not animate and
why, then build the rest with our tokens and a reduced-motion form.
```

```text
$prototype-first-ui prototype
Choreograph the first-run screen: what leads, what follows, what stays still.
Write the timeline before the code.
```

```text
$prototype-first-ui optimize
Audit every animation in the app. List what to remove, what to reduce and the
few places motion would help, with file and line. Change nothing yet.
```

```text
$prototype-first-ui optimize
The sidebar animation drops frames on phones. Name the cause before you touch
the code, and tell me what still needs a real device.
```

## Interaction

```text
$prototype-first-ui optimize
Review the interaction of the invitations flow: keyboard only, pointer, touch,
interruption, slow and failing requests. Before and after for each finding.
```

```text
$prototype-first-ui prototype
Build the filter sheet so it follows the finger, dismisses on a flick and can
be caught mid-close. Use our existing drawer component if it can do this.
```

```text
$prototype-first-ui optimize
Our web app feels like a website on phones: sticky hover, a flash on tap, the
page zooms into inputs. Fix the causes and say which need my phone to confirm.
```

## Platform and copy

```text
$prototype-first-ui optimize
We hand-built our dialogs, menus and accordions. Tell me which the browser can
do natively now, what we would gain, and what must stay because of our support
policy.
```

```text
$prototype-first-ui critique
Review the copy on the pricing page. Which lines would still be true with a
competitor's name in them, and which facts are you missing to fix them?
```

## Stress test

```text
$prototype-first-ui optimize
Stress-test the member list with realistic worst-case data: long and one-letter
names, unbreakable emails, missing fields, 0, 1 and 3,907 members. Show me what
breaks at 320px and at 200% zoom, and what held up.
```

## Critique

```text
$prototype-first-ui critique
Our settings page looks dated. Review it at mobile and desktop widths in light
and dark, check it against the quality standard with screenshots as evidence,
rank the fixes, and ask me what you cannot measure. Do not change production code yet.
```

## Design system

```text
$prototype-first-ui system
Build this project's design system from the existing brand and components:
semantic tokens with light and dark modes, contrast checked in both, component
states, motion tokens and a gallery. Keep it in this project; do not install
global skills.
```

```text
$prototype-first-ui system
Re-brand the starter system around our teal (#0f766e). Generate the ramps,
re-point the accent roles, keep every declared contrast pair passing, and build
CSS, iOS, Android and Flutter outputs from the one token file.
```

## Dashboards

```text
$prototype-first-ui prototype
Turn this CSV into a dashboard prototype. Define each metric and its
comparison, check totals and filters against the rows, and design loading,
empty and stale states.
```

## Product UI lifecycle

```text
$prototype-first-ui audit
Record this product's current screens, actions, states and interfaces in
docs/ui/capabilities.md, including how often each surface is used.
```

```text
$prototype-first-ui approve
I approve the current designs/<project>/index.html. Record its approval and
create the design-only commit.
```

```text
$prototype-first-ui implement
Implement <feature> from the approved designs/<project>/index.html at design
commit <SHA>, including its motion table and worst-case fixture.
```

```text
$prototype-first-ui sync
Compare the production <surface> with its approved prototype and fix
implementation drift.
```

```text
$prototype-first-ui verify
Check <feature> against its approved prototype: interactions, motion, content,
responsive layout, themes and keyboard accessibility.
```
