# Optimize

**You own focused findings on how an interface feels and holds up, each with a
lane. You do not own redesigning it under the name of polish.**

Enter when: an existing interface or an approved prototype is to be improved
in feel: motion, interaction, touch, resilience. Production edits: defect
repairs only; design findings go through [prototype](prototype.md).

## Steps

1. Run the passes the request names. Each produces a findings table that
   assigns every finding a lane.

   | Pass | Method | Output |
   |---|---|---|
   | Motion audit | Inventory every animation and run it through the gate in [motion](../motion.md#motion-audit-adding-and-subtracting) | Remove, reduce and add lists with file and line |
   | Interaction review | Keyboard, pointer, touch, interruption, slow and failing paths ([interaction](../interaction.md#interaction-review)) | Before, after and why per finding |
   | Touch and phone | The symptom table in [interaction](../interaction.md#touch-and-phone-browsers) | One declaration per finding, and what needs a real device |
   | Stress test | Worst-case data through the same boundary as demo data ([stress test](../stress-test.md)) | Broken, ugly and fragile findings, decisions, what held up |
   | Performance of motion | Properties, drivers and what else the page is doing ([motion](../motion.md#performance)) | The named cause for each dropped-frame symptom |
   | Platform pass | Hand-built overlays, menus, disclosures and carousels against what the browser provides ([web platform](../web-platform.md)) | What to replace with a native element, and what must stay |
   | Copy pass | Fact sheet, tells and the competitor-swap test ([landing pages and copy](../landing-page.md#copy-where-generic-comes-from)) | Lines to cut, lines that need a fact, and the facts still missing |

2. Apply defect repairs directly; take everything else through `prototype`,
   review and approval.
3. Never report "smooth" or "fixed" from a fast development machine or desktop
   emulation alone; say which findings were seen and which were inferred from
   code.

## Done when

- Each pass that ran has its findings table, every finding with a lane.
- Each repair is made, minimal, in its own commit, with the prototype updated
  where the two would otherwise disagree.
- What was seen is separated from what was inferred, and what needs a real
  device is named.

## Report

The findings per pass, the repairs made with their commits, the design changes
proposed, and what was not felt on a device.

Next: [prototype](prototype.md) for the design changes the user wants.
