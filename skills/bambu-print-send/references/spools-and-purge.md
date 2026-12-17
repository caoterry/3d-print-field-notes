# Spools, slots and purging

Observed on a P2S with one AMS 2 Pro and Bambu RFID spools. Auto Refill rules come from Bambu's wiki (read through search summaries) and the Bambu forum; check your own model's wiki page when a rule matters.

## Choosing the spool and slot (every job, from scratch)

1. **List the spools that match the job's filament exactly:** brand, type and color (Bambu PLA Basic white and Bambu PLA Pure white are different types).
2. **Take the oldest one,** meaning the opened, partly used spool, unless the house rules say otherwise. Most users want one open spool per filament, not several half-used ones. Auto Refill also continues from the slot you map to, so mapping to the newer spool means the older one keeps sitting there.
3. **Decide whether it will finish the job.** Compare its remaining weight with the job's grams, allowing for the estimate's error (below) and up to ~10 g flushed if Auto Refill switches spools.
4. **If it may not finish:**
   - functional parts: map the old spool, keep Auto Refill on, and mention the likely switch;
   - display pieces, where a blob or line would show: tell the user before sending and let them choose between the old spool with a mid-print switch and the newer spool with no switch. Log their choice and the reason.
5. **If the previous job or a relayed instruction names a different slot without a reason, ask before sending.** This is the exact miss that led to this skill: a relayed note said "slot 2", the previous job had used slot 2 for a reason that no longer applied, and the job went out on a full spool while slot 1 still held a partly used one of the same filament.
6. **Check the mapping in the send dialog every time.** Studio fills it in automatically; whether its choice prefers the emptier spool is not confirmed. Change it when it doesn't match your decision, and don't change it without one.

## Loading a new spool when the AMS is full

This is the user's physical step: give all the steps at once. Choose which spool comes out by these rules, and say why:

1. Keep Auto Refill pairs together (two identical spools that back each other up).
2. Take out the spool with no job planned for it soon.
3. Mind drying temperatures: PETG dries at 65 °C, which softens PLA. If the AMS will dry PETG, PLA should not share it.
4. Insert the new spool while the toolhead is unloaded, so its RFID tag is read (a loaded toolhead blocks reading: Unload, then Re-Read).

## Refills (a coil without a spool)

- A refill must go onto an empty reusable spool before it can go in the AMS. If no spool is empty, the choices are: finish an old spool first, ask the user about a spool they have elsewhere, or a printed refill spool (a model of its own: vet it first). Don't plan a job on a refill until one of these is settled.
- Bambu refills carry their RFID tags on their own core, so the AMS reads the refill's filament, not the old spool's. Remove the old core with the old tags.
- Fitting it (Bambu's steps, user's job): open the reusable spool, line up the notch, close until it clicks; cut only the strap next to the filament end, thread the end into the spool's edge hole, then cut the rest; press the coil outward against both walls so loops can't drop into the side gap.

## Auto Refill (AMS filament backup), AMS 2 Pro

- **Both spools must be in the AMS before the job is sent.** A spool added mid-print is not read and does not join the group.
- **They must match exactly:** brand, type and color (the P2S screen guide also lists nozzle temperature). Bambu RFID spools of the same product match automatically. One RFID spool plus one manually set spool is the combination most likely to fail. An external spool doesn't take part.
- **Order:** the slot mapped in the send dialog first; when it runs out, the lowest-numbered matching slot, then upward. The on-screen arrow suggests a loop, but starting from slot 3 the order is 3 → 1 → 2 → 4.
- **At the switch,** the old spool's tail left in the tube is pushed through the nozzle and purged (up to about 10 g, a few minutes), and the part may get a small blob or line at that layer.
- **Failure causes:** the tape holding the filament end to the spool core sometimes doesn't release (jam or no switch); mismatched color or brand; manually pausing and unloading mid-print.
- You can see the group on the printer screen (Auto Refill) or Studio's Device page (needs full-screen control on macOS; see `studio-macos.md`).
- Newer Studio versions relax the matching rules for some printers only; they did not apply to P2S + AMS 2 Pro as of late 2026.

## How much is left on a spool

- **Where to read it:** Bambu Handy's spool page in the filament library shows a current net weight in grams. Studio only shows a level bar on the slot (hard to read on dark filament). The printer screen shows a percentage.
- **How it's measured:** the RFID tag stores full weight, material and color, not what's left. The AMS measures how much filament one turn of the spool feeds, infers the remaining winding, and shows percent × full weight. That's why values come in steps of 10 g. It is not decremented by slicer grams.
- **Accuracy:** treat it as a fuel gauge, roughly ±50–150 g, worst near a full spool (one nearly full spool showed 940 g where the slicer tally said 755 g). Manual edits in the app are overwritten at the next sync.
- **When it matters, use the smaller** of the AMS estimate and your own tally from the print log. If Handy's list doesn't say which slot a spool is in, match spools by the Device page's level bars or treat the lower value as the oldest spool's; with no tally at all, plan on the AMS value minus 150 g. For an exact figure, weigh the spool and subtract the empty spool (Bambu reusable spools are roughly 210–260 g empty).
- **Re-Read** re-measures. A spool flipped over may be seen as a different spool (two tags).

## Purging after a darker filament

**Why it's needed:** at the start of every job the printer purges a fixed amount set in its start G-code. That amount doesn't depend on the previous filament, and Studio's **Flushing volumes** only govern color changes inside a job, so raising them changes nothing for this. Going from black to white, leftover black can grey the first layers. Don't edit the start G-code; forum advice is that mistakes there can damage the printer.

**Options, in order of preference:**

1. **Order the jobs** so light-colored ones run before dark ones.
2. **Skirt loops** (Process > Others), up to Studio's maximum of 10. The skirt prints first, so the leftover goes into it. About 0.5–0.7 g and 1.5–2 minutes. Once the user has decided the cost is fine, don't re-ask every time.
3. **Manual purge before the job** (for a dark PETG to light PLA change, where a skirt alone hadn't been tested):
   1. Device page: select the light spool's slot, **Load**. The printer heats (250 °C was observed), loads, and pushes out the old filament.
   2. Set the nozzle to the load temperature again and press **Extruder down** repeatedly (30 presses about 3 seconds apart were used; the length per press was not verified).
   3. Turn the nozzle heater back off.
   4. Ask the user to look at the purge waste behind the printer: the last piece should be the clean light color.
   5. If you need the AMS to read another spool afterwards, **Unload** first: with filament in the toolhead the AMS can't read RFID. The tested path unloaded before sending; whether leaving it loaded changes the job's own start purge is unverified.
   On macOS every AMS control here needed full-screen control; the whole procedure took about 8 minutes. Ask first.
4. **A small sacrificial object** on the plate, printed in the light color.
5. **Accept** a slightly grey bottom, if the user prefers.

**What has been tried:**

| Nozzle held | Next job | Extra purge | Result |
|---|---|---|---|
| black PETG | white PLA | none | lowest layers visibly greyish |
| white PLA | black PETG | 8 skirt loops | no white visible in the skirt or the part |
| black PETG | white PLA | manual Load and extrude, plus 8 skirt loops | purge waste came out pure white; the part's bottom wasn't reported |
| black PLA | white PLA | 10 skirt loops | bottom not grey (the user checked) |

Light to dark, or same color, needs no purge. A skirt the user has settled on as a default stays, without re-asking. Light to dark (white PLA to black PETG) is the easy direction: PETG loads at 245–250 °C, the white PLA left in the nozzle is runny at that temperature and leaves with the normal start purge, and a trace of white in black doesn't show. A skirt is enough.

**Tell the user before sending:** what the nozzle holds, which option you'll use, and its cost. After the job, ask them to glance at the underside; if it's grey, try the next option up for that pair next time and note it in the printer notes.

## After every job

Write down what the nozzle now holds (the printer returns filament to the AMS at the end of a job, but residue stays in the nozzle). The next session needs it for the purge decision.
