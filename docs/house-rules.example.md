# 3D printing house rules (template)

Copy the section below into your project's CLAUDE.md, or into a notes file that CLAUDE.md points to, and replace every `<...>`. Delete lines that don't apply. `bambu-print-send` and `makerworld-model-scout` read these rules at the start of every job: the skills supply the procedure, this file supplies your values.

Keep it current. When something changes (a new spool, a nozzle swap, a plate on the printer), update it here. The skills trust the live printer and the newest note over older text, and will point out lines that look stale.

---

## 3D printing

Last updated: <date>.

### Printer

- Printer: <model, e.g. "Bambu Lab P1S">. Multi-colour unit: <AMS model and number of slots, or "none">.
- Nozzles: <owned sizes and types>. Installed now: <size and type>.
- Build plates owned: <e.g. Textured PEI, Smooth PEI>. On the printer now: <plate>.
- Where it sits: <floor, desk, shelf, enclosure; which room>. Who can reach it: <pets, children, nobody>.
- Slicer: Bambu Studio <version> on <operating system>.
- Printer notes (quirks learned so far): <path to a notes page, or "none yet">.

### Approval and screen use

- Who approves a print: <"only me">, by naming the model and saying to print it. Questions such as "should we print X?" are discussion, not approval.
- Go-aheads relayed by another session: <"accepted when they quote my words" / "always confirm with me">.
- Screen: <"ask before taking full-screen control" / "background only">. Don't watch the first layer unless I ask.
- Unattended and overnight printing: <allowed / not allowed / "ask for jobs over N hours">.

### Materials

- Allowed at home: <e.g. PLA, PETG>.
- Not printed at home: <e.g. ABS, ASA>, because <reason>.
- Food contact: <"only <brand and type> for parts that touch food" / "nothing printed touches food">.
- Pets: <material, minimum wall thickness, no small detachable parts, nothing they can chew loose / "no pets">.
- Children: <rules / "no children at home">.
- Parts that get wet, hot or go outdoors: <material and any rule>.

### Ventilation and noise

- While printing: <door closed or open, exhaust fan, window, air purifier>.
- After printing: <e.g. "keep the purifier on for an hour">.
- Noise: <"Standard speed is fine" / "use Silent mode" / "try quieter slicer settings first">. Who switches the speed mode: <"I do, on the printer" / "the agent">.

### Filament

- In the AMS: <slot 1: brand, type, colour, opened or new>; <slot 2: ...>; <...>.
- Owned but not loaded: <...>.
- Ordered, delivery not confirmed (ask before relying on these): <...>.
- Refills waiting for an empty reusable spool: <...>.
- Spool policy: <e.g. "finish the oldest open spool of a filament first; Auto Refill on for identical pairs">.
- Purge after a darker filament: <e.g. "10 skirt loops is my default; no need to ask" / "ask each time">.

### Colours and look

- Colours I like: <...>. Colours I don't want: <...>.
- Parts that get assembled: <e.g. "contrasting colours; the part that receives the other in a light colour">. Tell me the colours before sending.
- Display pieces: <layer height, maximum size as width × depth × height, subjects I like or don't>.

### Choosing models

- Common objects and standard parts: look for an existing model first; design only what nothing existing fits.
- How deep to research: <"survey the whole category" / "a quick look is fine">. Helper agents: <allowed / not>.
- Size references I liked or rejected: <...>.
- Modular systems in use: <e.g. "Gridfinity: 42 mm grid, 7 mm height units, stacking lip; spec at <path>">.

### Buying

- <"Never buy anything; list what is needed and I decide.">
- <Any purchase pause, with its end date.>
- <Other rules, e.g. "buy only for a problem I already have; a discount is not a reason".>

### Print log and planning notes

- Print log: <path>. Format: <"match earlier entries" / "the template in bambu-print-send's references/print-log.md">.
- Queue or planning notes: <path>.
- Keep account names, printer serial numbers, access codes, IP addresses and order details out of the log.
