# Printer and AMS gotchas

**Scope:** observed on a Bambu Lab P2S with one AMS 2 Pro (late 2026; firmware version not recorded), Bambu RFID spools, PLA and PETG. Items marked *(wiki)* come from Bambu's wiki, which blocks automated fetching, so they were read through search summaries; items marked *(forum)* come from the Bambu forum. Most of this applies to other Bambu printers with an AMS, but check your model's wiki page before relying on a detail. When the user reports a problem, ask what the printer screen shows (any HMS error code) before reasoning from this list.

## AMS loading and reading

- **Preload then retract is normal.** After a spool is inserted, the AMS pushes the filament up to the printer's inlet and then pulls it back to wait; it only goes into the toolhead when a job starts. One user reported this as "stuck"; three rounds of hardware troubleshooting later, the printer turned out to be ready all along. Abnormal: the filament backing all the way out of the inlet, mostly right after drying while the AMS is still warm *(forum)*.
- **The orange PTFE inlet on the back and the blue tube clip are normal parts.** The blue clip comes off only to pull a tube out, and goes back on afterwards.
- **No RFID read while the toolhead is loaded.** If filament is loaded in the toolhead (for example after a manual Load to purge), a newly inserted spool shows "?" with no error. A manual Re-Read then says, in effect, "the filament is loaded to the toolhead, please unload the filament and try again". Fix: Unload (about 1.5 minutes), then Re-Read (about 30 seconds).
- **A spool inserted mid-print is not read, even after the print ends** on the AMS 2 Pro (the first-generation AMS re-read it). It stays "?" until you Re-Read it *(forum)*.
- **The printer returns filament to the AMS at the end of each job** (in the end G-code), which is why reading usually works between jobs. Disabling that to save filament keeps the toolhead loaded and blocks reading; don't change it.
- **Read on insertion, read on startup, remaining-capacity estimate and Auto Refill** are AMS options on the printer (Settings > AMS Options on P2S). Factory defaults weren't confirmed; check them once.

## Auto Refill

See `spools-and-purge.md`. In short: both spools in the AMS before sending, exact brand, type and color match, mapped slot first and then the lowest-numbered match, the old tail is purged at the switch, and the end-of-spool tape occasionally prevents a switch.

## Remaining weight

See `spools-and-purge.md`: an AMS estimate in 10 g steps, roughly ±50–150 g, worst near a full spool, not reduced by slicer grams.

## Start-of-print purge

- A fixed amount, set in the start G-code; not controlled by Flushing volumes, which only apply to color changes inside a job *(forum, a P2S thread)*. Use the methods in `spools-and-purge.md`. Don't edit the start G-code.
- In the P2S start G-code the filament-change section is just the tool-change commands; the amount is decided by firmware, followed by a 40 mm purge line along the front of the plate.

## Speed modes

- Modes (relative speed and acceleration): Silent 50%, Standard 100%, Sport 124%, Ludicrous 166% *(wiki)*. Sport and Ludicrous scale motion without respecting volumetric-flow, bridge or overhang limits, so quality can drop *(forum)*.
- Chosen after the job starts on the printer screen, in Handy, or on Studio's Device page. It can't be set as a default and isn't in the send dialog *(forum)*.
- **Silent time display:** when you switch, the printer multiplies the remaining time by 2 and doesn't recompute. Observed on a 0.08 mm statue: 15 h 8 min became 30 h 12 min on screen; slicer simulations gave 1.35× (speed halved) to 1.47× (speed and acceleration halved), and the print finished hours before the displayed time. Reason: detailed parts are mostly short moves that never reach full speed, so they're limited by acceleration (√2 ≈ 1.41 when it halves); long straight moves really take 2×. Bambu's speed-mode table gives 50% for both speed and acceleration in Silent *(wiki, read on another model's page)*, and a forum G-code teardown on an X2D showed the same (`M220 S50` plus acceleration 50%); not checked on a P2S's own G-code.
- **Switch at the start.** Bambu's wiki says slower printing makes surfaces glossier, and forum users report a visible band where the mode changed mid-print. If a switch is unavoidable, do it in the bottom few millimetres.
- **Silent doesn't change fans.** If the user minds fan noise, Silent won't help.
- **Quieter without Silent (sliced, not yet heard on a machine):** lowering only travel speed and travel acceleration (1000 → 300 mm/s, 10000 → 4000 mm/s²) added 6–7% to two High Quality jobs, versus +100% shown for Silent. Almost all of that time came from the acceleration, not the speed cap, because most travel moves are under 10 mm. Treat this as an option to offer, not a recommendation, until someone has listened to it.

## Plate and bed

- Plate type in the job must match the plate on the bed; the camera checks and pauses on a mismatch *(wiki)*. Third-party plates may not be recognized.
- Textured PEI: wash with dish soap and warm water, no acetone; alcohol smears oils on the texture *(wiki)*. Handle by the edges. Wipe the bed before placing the plate: debris pressed in while hot damages the magnetic sheet *(wiki)*.
- Let the plate cool before removing PETG parts.

## Purge chute and surroundings

- Purge waste exits at the back. Leave at least 10 cm behind the printer *(wiki)*. Purge pile-up detection has missed at least once *(forum)*.
- The camera's first-layer and spaghetti detection rely on the chamber light; turning the light off manually can stop it turning on automatically. Detection is weaker with dark filament and has both false alarms and misses *(forum)*. Don't treat it as a safety net.

## Drying (AMS 2 Pro)

- On a P2S the printer can't heat or move while the AMS dries unless a separate switching adapter is installed *(wiki)*.
- PETG drying temperature (65 °C) softens PLA: take PLA spools out first. PLA Basic usually doesn't need drying *(wiki)*.
- The humidity reading is the air in the box, not the filament, and is unreliable below about 20% *(forum)*.

## Runout or jam mid-print

Put the new spool in the same slot, push the filament in about 10 cm until the AMS grips it, press Resume (sometimes twice), and Re-Read that slot after the job *(forum)*. On an HMS error, check in order: the spool turns freely, the PTFE tube isn't kinked or loose, the buffer, the AMS hub, then the nozzle and cutter *(wiki)*.

## Studio quirks that affect sending

- **CLI log line "Invalid T command (T65535)":** harmless; it's the end G-code's unload command, which the time estimator doesn't recognize.
- **A Studio build in spring 2026 left the nozzle hot after a print** (fixed in 2.6.0.51, per forum users). Keep Studio updated and check that Idle Heating Protection (Settings > Safety Options on P2S) is on *(wiki, forum)*.
- **Hotend swaps:** for a 0.2 mm nozzle on P2S, set Nozzle Type to Stainless Steel on the printer first, or 0.2 isn't offered; then switch Studio to the matching printer preset *(wiki)*. Re-check the printer preset before slicing after any nozzle change.
