# Motor Controller – Design Decisions

Summarized from the Gemini conversation in
`gemini-motor-controller-conversation.pdf` (kept locally in this folder, not in git)
(138 pp., started 2026-12-01, published 2026-12-24). Gemini wrote most of the technical
content, so items under "Needs verification" are my own review notes, not settled facts.

## Goal

One microcontroller-based motor-control architecture that scales across three machines:

1. **Sailrite Ultrafeed LS-1** sewing machine – the first prototype. Complaint: poor low-speed control.
2. **1975 Robert Brent potter's wheel** – gets the same controller once it is solid.
3. **1956 Monarch 10EE lathe** – long-term target (see "10EE path" below).

## Motors

| Machine | Motor | Rating |
|---|---|---|
| Sailrite LS-1 | Series-wound universal, 2-pole (TM-1150) | 110 V, 1.5 A, 150 W in / 75 W out, ~6,000-6,600 RPM |
| Brent wheel | Permanent-magnet DC | ~100 V, ~3-4 A, 1/3 HP |
| 10EE | Reliance Type T, frame CT-225, 3 HP, 60-min duty | Armature 230 V / 12 A; shunt field 115 V / 0.97 A; 1150-4000 RPM (field weakening) |

The 10EE motor is stamped "shunt" but also has a light series stabilizing field (S1/S2).
The lathe's current drive is a Control Techniques Focus 3R (F3R2C, 2 HP, 4-quadrant SCR). It tops out
at 180 V / 10 A, so the lathe reaches only about half its rated RPM and has no field weakening.
The field is fed from a separate bridge off 120 V AC (L1 to neutral, about 106 V DC).

## Decisions made

### Architecture
- **MCU:** STM32G4 on a plug-in **NUCLEO-G491RE** (US stock; the NUCLEO-G474RE was unavailable in the US, and the G491 has the same TIM1, COMP3 and DAC3 features used here; the original design assumed the G474RE and it remains a drop-in alternative), in female Morpho headers rather than soldered in.
  Reasons: HRTIM for a future PFC/AFE, hardware BKIN fault shutdown, internal comparators/DACs,
  hardware quadrature decoding, and no fine-pitch soldering. Keep the ST-LINK attached for USB telemetry and tuning.
- **Split the boards:** a reusable logic/control section and a swappable power stage, joined by an isolated interface.
- **Firmware:** cascaded loops (inner current about 20 kHz, speed 200-1000 Hz, outer position stubbed for the 10EE).
  Build the 10EE-style safety state machine even on the sewing machine.
- **Isolation:** the power stage is non-isolated and mains-referenced. Isolation sits at the logic boundary
  (isolated gate driver, isolated Hall current sensor, isolated aux supplies), so the pedal, sensors and debug port stay SELV.
- **Hardware safety:** hardware overcurrent trip into TIM1 BKIN; 10 k pull-down on the PWM line so the FET is off during reset.

### Sewing machine / wheel board (Rev 1)
- **Single-quadrant (1Q) chopper only.** No H-bridge, no field channel, no regen. The 10EE-specific
  parts are deferred. This cut the estimated cost from $158 to $109.
- **Rev 0 keeps the Sailrite windings together (revisited 2026-12-24).** Gemini offered splitting the series motor into
  armature and field to use as a 10EE testbed. Rev 0 keeps the motor as a 2-wire series motor. Splitting is now a candidate for **Rev 0a** (see the staged plan).
- **Power stage:** 120 V AC, fuse, NTC inrush limiter, bridge rectifier, ~165 V DC bus, low-side
  **SIHP15N50E-GE3** (Vishay, 500 V, 14.5 A, 0.28 ohm, Vgs max 30 V; replaces the 250 V IRFB4229PBF for margin), **STPSC10G065DY** (ST, 650 V, 10 A SiC Schottky, TO-220AC; replaces the zero-stock Wolfspeed C6D10065A) freewheeling diode, 47 k bleeder across the bulk cap.
  PWM at 20 kHz, max duty about 80% in firmware (revised from 65-70%: the cap is set by the off-time needed to sample VBUS; overspeed is handled by a speed limit and a tach vs back-EMF cross-check).
- **Isolation parts (changed 2026-12-27 for reinforced insulation; the cold side is touchable):** Infineon 1ED3121MC12HXUMA1 gate driver (replaced UCC5320SCDWVR on 2026-12-30 for stock: reinforced per VDE 0884-11, 5.7 kVrms UL, over 8 mm creepage, split outputs, 5.5 A, PG-DSO-8 300 mil; the UCC5320SC replaced the 3 kVrms UCC5350SBDR). Pinout differs from the UCC5320SC: 5 VEE2, 6 OUT-, 7 OUT+, 8 VCC2, so R2 is now the 4R7 turn-off resistor and R3 the 10R turn-on + Murata MGJ2D051505SC 5 V to +15/-5 V brick (5.2 kVDC; replaced the RECOM ROE-0515S, 1 kVDC functional only); TMCS1123B4AQDVGR (5 kVrms, replaced the basic-isolation TMCS1100). Earlier history: RB-1215S, TMCS1100A2/A3
  isolated Hall current sensor in series with the motor (sees both on-time and freewheel current).
- **Overcurrent trip:** STM32 internal comparator (COMP3) + DAC with TIM1 blanking, replacing the earlier
  LM393 and trimpot. Trip threshold is firmware-set (about 5-6 A Sailrite, 12-15 A Brent) and locked via the comparator LOCK bit before PWM is enabled. Sense on PA0, shared with ADC1.
- **Layout:** 4 mm isolation moat; only the aux power module, gate-driver brick, gate driver and current
  sensor cross it. Tight C2/D1/Q1 switching loop and Kelvin source return.
- **Assembly:** DIY (0603/0805, SOIC-8 at 50 mil, through-hole power parts). JLCPCB PCBA only makes sense for 2-3+ boards.
- **Cost:** about $117 for the first version, about $143 after the longevity changes, with spare PCBs left over.

### Speed and position sensing (Sailrite)
- **Closed-loop speed with a tach.** Sensorless back-EMF does not work on a series motor.
- **Tach on the black jackshaft pulley (36T), not the balance wheel.** The drivetrain is toothed belts (no slip) and
  the jackshaft is away from the commutator noise.
- **Drivetrain:** 10T motor pinion to 36T jackshaft (3.6:1), then 11T jackshaft pinion to 88T handwheel (8:1; user-confirmed). Total **28.8:1**,
  so about 208 stitches/min at 6,000 RPM (about 229 at 6,600).
  Naming note: the conversation calls the handwheel the "balance wheel". That is Sailrite's catalog term and an old sewing-machine name for the handwheel.
  On this machine it is a lightweight plastic wheel, so it is not a flywheel and adds little inertia.
- **Quadrature from day one:** 4 magnets on the jackshaft pulley, two DRV5023AJQDBZR (SOT-23; TO-92 was out of stock) Hall switches
  offset 22.5 degrees, read by TIM4 encoder mode (PB6/PB7). With 8:1, that gives 4 magnets x 4 (quadrature decode) x 8 = **128 counts per stitch** (2.8 degrees of main-shaft angle), and 32 tach edges per stitch per sensor, a power of two so scaling is exact. This handles the user turning the
  handwheel backwards by hand.
- **Index:** a third Hall sensor and one magnet on the balance wheel (PB10) for absolute needle position after power-up.
- **Speed floor (design target, decided 2026-12-24): 20 balance-wheel rpm (20 stitches per minute).** Below that the machine only crawls under position control for needle stop. For comparison, Sailrite lists its WorkerB drive at 1 stitch per second (60 per minute) and 30 per minute with the Monster II wheel; commercial servo drives are reported at tens to hundreds of motor rpm (forum and retail sources, not official specs). At 28.8:1, 20 balance-wheel rpm is about 576 motor rpm. If it holds smoothly on the bench, lower can be tried later; a speed observer and torque feedforward are the fallbacks if the bottom end is rough.
- **Speed estimate:** use edge timing (M/T, `firmware/app/tach.c`), not a fixed-window count. At 57.6 counts per motor rev a 10 ms window resolves only about 104 rpm; the simulation showed the window method hunts and edge timing does not.
- **Optional, only if bench ripple needs it: magnet-spacing correction.** Keep a 16-entry table (one factor per quadrature slot per jackshaft turn) and multiply each edge interval by its slot factor. Learn the table at steady speed by averaging each slot over many turns, store it in flash, and use the balance-wheel index to fix the slot phase at power-up (the 88T:11T ratio is exactly 8:1, so the index always lands on the same jackshaft phase). CPU cost is small: under 0.5% at 5,000 motor rpm on the G491. The error repeats once per jackshaft turn (about 3.7 Hz at 800 motor rpm), inside the speed-loop bandwidth, so it matters most at low speed. Measure the real ripple first.
- **Needle mode and set (decided 2026-12-24).** A 3-position centre-off switch (J7 pins 1-2: UP, FREE, DOWN; PC8/PC9) selects the mode, and a momentary button (J8; PC6) sets the stop position for the current mode.
  Positions are stored as **counts after the balance-wheel index pulse**, so changing belts needs no recalibration. The set button is **ignored** in FREE mode, before the index has been acquired, while the pedal is pressed, while the motor is driven (duty above zero or current above about 0.15 A, with a 200 ms hold-off), and while the wheel is moving, including hand-turning (any tach edge in the last 250 ms). Setting a position therefore means: hand-turn to the position, let go, then press set (`firmware/app/needle.c` and `activity.c`, tested). Only set it again if the index magnet or sensor is moved.
  The coast lead angle is learned automatically from each stop (the board cannot brake), and a count other than 128 between index pulses flags a skipped belt tooth.
- **Stop plan (decided 2026-12-24):** on pedal release in UP or DOWN mode, plan a steady speed decrease to the 20 rpm crawl speed, landing the crawl entry shortly before the next stop position, then cut power at the target. A fixed crawl speed makes the final coast the same every time, so the learned lead angle stays near zero.
  **Time target:** pedal release to stop within the greater of about 250 ms or one stitch. This is a tuning goal, not a hard requirement, and may be relaxed (for example to 500 ms). It is only reachable if the machine slows at least as fast as the plan asks: the board cannot brake, so the deceleration is limited by friction and load. Required deceleration at the balance wheel for 250 ms: about 200 rad/s2 from 500 rpm, 96 from 250 rpm, 14 from 100 rpm (1 stitch limit).
  **Gate:** before relying on it, measure the natural coast-down at the bench (spin to about 500 rpm, cut power, log the tach). If it is too slow, the fallback is a dynamic brake (a small FET and power resistor across the motor, switched on at release). If the plan overshoots, the machine crawls on to the next stop position, up to one stitch at 20 rpm (about 3 s).
- **Needle stop** (needle up, needle down for pivoting, direction change) is done by crawl and coast to a firmware-set angle, with no
  braking hardware.
- Epoxy the magnets (not CA glue).

### Foot pedal
- Reuse the stock SM-032 triac-dimmer pedal. Isolate the slide pot from the triac circuit and wire it as a 3-wire
  3.3 V pot: 3V3 to the end that reads 0 ohms at full press, GND_ISO to the other end, wiper through a 10 k series resistor to **PA1**.
- Measured pot: **186 k** end to end, with an intentional open "rest" zone at pedal-up.
  Keep the 186 k pot to avoid mechanical changes to the pedal.
- Add a **1 M pull-down** and a 100 nF-1 uF cap at PA1, a long ADC sample time, and a 100-200 Hz poll.
  The open rest zone then reads 0 V, which is a fail-safe stop.
- A contactless linear Hall pedal (DRV5055A4) is the long-term alternative. It needs window fault checking in firmware
  (for example valid range 0.35-2.95 V) so a broken wire cannot command full speed.

### Longevity plan (40-year goal)

Treat 40 years as a **repairability and availability** goal, not an MTBF number. At about 100 hours of use a year the board sees
only about 4,000 powered hours in 40 years, so calendar aging (seals, contamination, obsolescence) matters more than wear.
This section is my own engineering judgment, not from the Gemini conversation. It replaces the earlier longevity bullets.

**Main risks, ranked:** electrolytic caps (including ones inside potted modules); transients and ESD (mains surges, hot-plugged
pedal/tach cables); contamination (lint, oil, humidity, and conductive clay dust on the wheel); connectors and heavy parts stressing
joints; obsolescence of the Nucleo, gate driver and current sensor; consumables (brushes, timing belts, pedal pot).

**Actions**
- **DC bus cap:** the earlier 50 uF film swap is too small (see "Needs verification"). Holding ripple to about 20 V at 1 A needs roughly 400 uF.
  Options: a heavily derated 400-450 V, 105 C electrolytic (about 4,000 powered hours is far below its rating) with a spare; or a small film cap with firmware
  feed-forwarding duty to the rectified waveform, which gives less torque near line zero-crossings and needs testing on the series motor.
- **Aux supply (decided, 2026-12-24): a single 5 V rail.** A Mean Well **IRM-10-5** (5 V, 2 A, DigiKey 1866-3032-ND, about $7.40, about 2,400 in stock) feeds the Nucleo's **E5V** pin
  (JP5 on pins 5-6) and a Murata **MGJ2D051505SC** (5 V in, +15 V / -5 V out, 80/40 mA, 5.2 kVDC isolation, about $9.49 on DigiKey, seen in stock 2026-12-27) that makes the floating gate-drive supply (the -5 V rail is the gate off-bias via the driver VEE2 pin; R26 loads it). Originally the RECOM ROE-0515S.
  This replaced the earlier 12 V module + RB-1215S + 9 V linear regulator. The RB-0515S was dropped because it showed 0 stock and a 37-week lead time at DigiKey US.
  The 60 Hz transformer alternative (Triad FS12-500-C2 + bridge + polymer caps + LM2940-12) was also dropped: it avoids hidden electrolytics but adds weight, a heatsinked regulator and a larger moat crossing.
  Mount the module for easy swap and keep a spare. The ROE brick is unregulated and its spec holds only from 10% to 100% load, so R18 (2.2 k) keeps it loaded; measure its output at bring-up.
  Fallback gate-supply parts if the ROE is unavailable: Murata MGJ2D051505SC (+15/-5 V, about $9.49), XP Power SCT01F05S15 (about $2.59, lower stock).
- **Derating (decided 2026-12-24): move to a 500-650 V FET.** High line is about 132 V AC, about 187 V on the bus, so the IRFB4229 (250 V) has thin margin once inductive ringing is added. Target: N-channel, 500-650 V, TO-220-3 (same G-D-S footprint), Id of 10 A or more, Rds(on) of 0.35 ohm or less, in stock at DigiKey. Higher-voltage parts have higher Rds(on), which is acceptable at sewing-machine current but needs rechecking for the wheel (about 3 A) and the lathe. **Chosen: Vishay SIHP15N50E-GE3** (DigiKey SIHP15N50E-GE3-ND, 11,201 in stock, $3.32): deepest stock of the candidates, +/-30 V gate rating, and a slower, more forgiving edge than the newer superjunction parts. Alternate if 650 V is wanted: ST STP28N65M2.
  Keep resistors under 50% power (metal film). Mechanically support heavy parts (large caps, heatsink).
- **Surge and ESD:** MOV RV1 (Bourns MOV-14D241K, 150 VAC class, 14 mm; chosen 2026-12-30 because high line is about 132 V rms, which leaves about 12% headroom, where a 130 VAC part would sit at high line; datasheet: clamp 395 V max at 50 A, 4.5 kA, 63 J, 150 Vrms; the clamp rises at higher surge current, so check it against the 450 V bus cap) across L and N after the fuse, footprint placed at the top edge between J1 and RT1; Rev 0 decision (2026-12-30): no separate thermal fuse, the inlet module's fuse is the only protection if the MOV fails short (MOVs wear out after surges; revisit for Rev 1); TVS diodes and series resistors on every external input
  (pedal, tach, index; the run/enable switch was dropped 2026-12-25 because the inlet module has the power switch); locking connectors, gold-plated where the mating pins are.
- **Environment:** conformal-coat the cold side; for the wheel use a sealed or gasketed enclosure; epoxy-encapsulate the nickel-coated neodymium magnets so they do not rust.
- **Firmware:** watchdog, brown-out reset, fail-safe defaults, power-up self-test; avoid frequent flash writes (store tuning parameters rarely, keep them in source).
- **Obsolescence:** at build time buy 2-3 of every active part (FET, diode, gate driver, current sensor, Hall switches) and a spare Nucleo; keep a second assembled board.
  Archive the KiCad project, BOM with alternates, firmware source and binary, and the exact toolchain (pinned versions, or a VM/container). Keep the ST-LINK attached.
  Write a one-page repair guide with test points and expected waveforms.
- **Consumables:** spare brush set for the universal motor, spare timing belts, and the pedal pot (DeoxIT F5 every decade, or switch to a Hall pedal).

**Priority by value per dollar:** (1) spares and archive; (2) surge/ESD protection and derated switches; (3) conformal coating and good connectors;
(4) bus-cap decision; (5) aux supply approach.

#### Conformal coating notes

A thin (about 25-75 um) insulating film over the assembled board; it protects against moisture, conductive dust, lint and salt, not liquids or mechanical damage.
My own engineering judgment, not from the Gemini conversation.

- **Need:** sewing machine probably not critical (cheap insurance against lint/humidity); potter's wheel worth doing (conductive clay dust) plus an enclosure; lathe sensible (oil mist, swarf) plus an enclosure.
- **Type:** acrylic (e.g. MG Chemicals 419D) is the default for a repairable board: easy to apply, solvent-strippable, with a UV tracer to check coverage under a blacklight.
  Urethane is tougher but harder to rework; silicone is flexible but can contaminate surfaces and is hard to recoat; epoxy/parylene is effectively permanent, so avoid.
- **Application:** clean flux residue first (IPA or flux remover) and bake out moisture; mask connectors, Nucleo headers, test points, trimpots and heatsink contact surfaces;
  apply 2-3 thin coats from several angles, no pooling; cure per the datasheet.
- **Cautions:** do not count on coating for creepage/clearance (the 8 mm moat must pass on its own); keep it off hot parts (FET, diode, heatsink area); keep it off Hall sensors and pedal connector contacts.
- **Scope:** coat the cold side only at first; the hot side has the most heat and rework, so leave it uncoated or coat it carefully once the board is proven.
- **Plan for Rev 1:** leave it uncoated until debugged, then coat the cold-side logic area and exposed traces with acrylic, and record the masked/keep-out zones in the repair guide.

## Staged plan and board strategy (decided after the conversation)

1. **Rev 0:** sewing machine on the NUCLEO-G491RE (or G474RE) in the existing Morpho-socket arrangement. KiCad project in `hw/rev0`, pin map in `hw/rev0/PINMAP.md`.
1a. **Rev 0a (candidate, not decided):** tear into the Sailrite motor, separate the field and armature windings, and add **field generation** to the board. The motor then becomes a separately excited DC motor. What that would involve:
   - A small field chopper (low-side FET, freewheel diode, current sense) from the bus, or a simpler regulated field supply, with its own overcurrent and **field-loss protection**. With a separated field, losing field current while the armature is driven lets the motor run away, so a hardware trip that opens the armature drive must not depend on firmware (same idea as the COMP3 trip).
   - It makes **dynamic braking** work: with the field held excited, an armature brake resistor (relay or FET) brakes properly, which a 2-wire series motor cannot do. That is what the planned stop at 220 rpm (about 270 ms, one stitch) may need.
   - It lets the sewing machine rehearse the field-supply and field-loss ideas for the 10EE, whose own design remains separate.
   - **Field scheduling (idea, 2026-12-24):** at high speed let the field current follow the armature current, as in the original series motor. In the low-speed regime (where speed control is the issue) hold the field at a fixed moderate level: high enough that back-EMF gives a usable speed signal and torque per amp is reasonable, low enough to avoid overheating. Notes:
     - The field winding is slow (its time constant is probably tens to hundreds of ms), so schedule it by speed regime, not by instantaneous torque, and use armature current for the fast torque loop.
     - When the field level changes at the hand-off, change the armature current inversely so torque does not step (torque ~ field x armature current).
     - Minimum copper loss for a given torque is when field loss equals armature loss, which is what the series connection gives if the two resistances are similar. A capped field at low speed costs some extra armature heating; the level is a trade-off to set from measured winding resistances.
     - The tach gives speed regardless, so back-EMF is a bonus observer, not the only speed signal. At 20 balance-wheel rpm (576 motor rpm) back-EMF is only a few volts and comparable to the armature I*R drop.
     - Never let the field reach zero while the armature is driven (hardware trip).
   - Before committing to Rev 0a, measure the natural coast-down at 220 rpm, and open the motor to see whether the field and armature can be separated cleanly.
   - Rev 0 pin planning (done): PA6 (TIM3_CH1) reserved for field PWM and PA7 (ADC2_IN4 / COMP2_INP) for field current and a field-loss trip; see `hw/rev0/PINMAP.md`.
2. **Sewing machine, single board spin:** a single **4-layer board with a bare STM32G491RET6 or G474RET6**, replacing the Nucleo.
   The user hand solders well (including 208-pin MQUAD EMCs on PixelFlow rasterizer boards), so the old 30-50 mil rule is relaxed to about **20 mil**.
   Dropping the dev board also removes the connector-longevity concern (see below).
3. **Potter's wheel:** a variant of the same board. Build two boards from one spin, with the wheel-specific parts (higher current, Brent pedal, 1/3 HP motor) as population options. The user may back-fit the wheel's single-PCB design into the sewing machine for longevity.
4. **10EE lathe:** a whole new design, reusing the STM32G4 family and the portable control core.

### Nucleo connector and sensing notes (Rev 0 only)
- Use gold-plated sockets and standoffs so the board is mechanically supported, not hanging on the header pins. Reseat and inspect at service intervals.
- Give the current-sense input a bias and valid window so an open or loose connection reads out of range and trips a fail-safe, not "zero current".

### Armature voltage channel (section G, Rev 0)
- **Why:** to watch the armature voltage live (including the 120 Hz bus sawtooth) and to enable a back-EMF estimate later. Added at the user's request; a "science fair" feature, not needed for the control loops, which use the tach and the current sensor.
- **What is measured:** the switch node, VSW (Q1 drain, D1 anode, motor M-). A divider (3 x 330k over 10k, 100:1) feeds an AMC0311R-Q1 isolated amplifier (AMC0311RQDWVRQ1; reinforced, 2.25 V input, single-ended output ratiometric to REFIN). REFIN is tied to 3.3 V, so VOUT = VIN / 2.56 V x 3.3 V: 2 V in gives 2.58 V out, straight to PC2 (ADC12_IN8). No op amp. U5 is an L78L33 for its 3.3 V high side. (The AMC1311B was out of stock; the AMC1311 without B needs 5 V and has 1% gain error.)
- **Why the switch node and not the bus:** armature voltage is VBUS minus VSW. In the PWM off-time the diode conducts and VSW is about VBUS, so sampling there gives the bus (the 60/120 Hz ripple). In the on-time VSW is about 0 (FET drop only). The ADC samples both, triggered from TIM1, and the firmware reconstructs the armature waveform. The duty cap (650 permille) guarantees an off-time.
- **Back-EMF bonus:** with discontinuous current (light load, low speed) the current reaches zero before the period ends and the diode stops conducting. The motor is between VBUS and VSW, so the late off-time VSW is VBUS minus the back-EMF (not the back-EMF itself). Sample VSW twice in the off-time: early, while the diode conducts (about VBUS plus 0.7 V), and late, after the current is zero. The difference, minus the diode drop, is the back-EMF, with no model of Ra. It only works in discontinuous conduction. A true differential M+/M- channel was considered and rejected as not worth the cost (about $5 more, larger common-mode error, and the drops it would capture are under 1%).
- **Dead zone (AMC0311R):** the datasheet linear range starts at 77 mV, so VIN below about 0.077 V (VSW below about 7.7 V at 100:1) is not measured. That covers the FET-on state, which we treat as VBUS minus I x Rds(on). Low speed is unaffected (VSW stays near VBUS). A VSW pegged at the floor with the FET off means back-EMF at or above the bus voltage: an overspeed flag. Output bandwidth 120-145 kHz, rise time 2.6 us. An optional 210 k bias resistor from 3.3 V to the divider output would move the zero into the linear range; not fitted.
- **Cost:** about $8-10 in parts (AMC0311R-Q1 $7.29, small LDO, 1206 divider resistors and passives). U4 now uses the DWV0008A land pattern (pads 10.9 mm apart, about 9.1 mm creepage on the board), the same as U1.
- **Field stage (Rev 0a):** field current is already reserved (PA7, own TMCS1100). Field voltage needs no new hardware: it is duty times the VBUS sample, and field voltage divided by field current gives the winding resistance (a field temperature proxy). A true field-terminal measurement would be one more AMC1311 channel, about $5, populated later.

### Bus capacitor sizing (decided 2026-12-24, sewing machine only)
- **Choice:** C1 470 uF 450 V snap-in (TDK B43548B5477M060: 35 mm dia x 47 mm tall, 10 mm pitch, 3000 h at 105 C, ripple 3.38 A at 105 C / 6.69 A at 20 C at 100 Hz per datasheet, 414 in stock on 2026-12-25. Chosen after the 400 V Nichicon LGW2G471MELC40 (44 wk lead) and Rubycon 400HXG470MEFCSN35X40 (20 wk) showed 0 stock; 450 V also gives more margin over the varistor clamp. Check the 47 mm height against any enclosure), C2 2.2 uF 450 V film next to Q1/D1. Voltage rating: a 400 V part would sit just above the clamp of the 150 VAC 14 mm varistor (Bourns MOV-14D241K, replacing S14K150) clamps near 390 V, so 450 V is the safer rating. Ripple current about 2 A rms, so the part needs 2.8 A or more at 120 Hz.
- **Sim with bus feedforward** (`duty = loop output x 165 / Vbus`, sim argument 7; assumed Sailrite-like motor Ra 8, La 30 mH, Ke 0.16, J 0.002, load 0.05 N.m; build flags in the sim header): below the duty cap the speed ripple is 0 rpm p-p at 4000, 2000 and 600 rpm for 100, 220 and 470 uF, with and without feedforward. The loops already reject the 120 Hz ripple, so feedforward changes nothing visible here. The 100 uF bus ripple is 52-58 V p-p at 1.3 A load, 10 V p-p at 0.5 A.
- **What the cap does change:** the top speed with the 65% duty cap (target 6000 rpm, the loop saturates): nominal line 4757 / 5308 / 5525 rpm for 100 / 220 / 470 uF; low line (108 V AC) 4262 / 4762 / 4960 rpm. Even 470 uF cannot reach 6000 rpm on this assumed motor: the duty cap, not the capacitor, is the main limit. Revisit DUTY_MAX_PERMILLE if full motor speed matters (the wheel and the machine's 220 balance-wheel rpm need about 6000 motor rpm).
- **Conclusion:** a smaller cap (about 220 uF) would cost little at the speeds a sewing machine normally uses, but costs top speed and adds mains-side peak current. Staying with 470 uF. Feedforward is still a good firmware feature; it needs the VBUS sample from section G. Motor values are assumptions, so repeat with measured Ra, La, Ke and J.
- **Inrush limiter (RT1, TDK B57237S0509M000, 5 ohm, S237 series; datasheet in `docs/datasheets/TDK_B57237_inrush-ntc.pdf`):** switch-on energy is about 7 J (0.5 x 470 uF x 170 V^2), about 8 J at the 187 V high-line peak. The datasheet's maximum switchable capacitance (application notes 1.6, IEC 60539-1 test: capacitor discharged through 1 ohm plus the NTC, starting at 375 V across the NTC) is 700 uF at 230 V AC and 2800 uF at 110 V AC for the 5 ohm row (confirmed from the table image; the 33 and 60 ohm rows differ). That is about 50 J per switch-on (my reading of the test conditions, not a figure TDK states), roughly 6x our energy. Cold peak current is about 187 V / 5 ohm = 37 A, below the test's roughly 62 A. Confirmed from the table: the 5 ohm row has Imax 5.0 A and Rmin 0.125 ohm at Imax. Not resolved: hot restarts (a hot NTC limits little, and the bus only bleeds down with tau = 47 k x 470 uF, about 22 s), so try quick power cycles at bring-up and watch the fuse.

### Enclosure and heat removal (decided 2026-12-25)
- **Aluminum box as the heatsink:** Q1 (TO-220), D1 (TO-220) and BR1 (GBU) mount to one wall through insulating pads. Q1's tab is the switching node (VSW) and D1's tab is the bus, both far from earth, so nothing may touch the box directly. Use silicone or mica pads with shoulder washers on the screws, thermal compound, and megger-test the finished insulation (bring-up item 0).
- **Mains entry:** IEC C14 inlet module with a single fuse holder, switch and filter on a panel: TE Corcom 4-6609959-3 (DigiKey CCM2175-ND, $30.82, only 6 in stock on 2026-12-25), flange mount, cutout 26.92 x 54.10 mm, 10 A / 120 VAC, 4.7 mm quick-connect tabs, voltage selector left on 115 V. Backup if it runs out: TE Corcom 6609102-2 (CCM2178-ND, $30.27, 173 in stock), the twin-fuse version with the same cutout (fuse both line and neutral). The Schurter DD12.9321.111 was dropped (0 stock, 17 week lead time). Check the datasheet for the fuse size (5x20 assumed; the P series also has North American 1/4 x 1-1/4 in holders), which conductor the single fuse protects, switch poles and the rear tab layout (CAD shows four blades). Filter leakage is under 0.5 mA per the TE P-series catalog (2 uA/5 uA or 0.25 mA/0.50 mA by model). J1 on the board is wired to it. The box is bonded to PE at the inlet's earth tab.
- **Layout consequences:** put Q1, D1 and BR1 in a row along one board edge with a SIDE wall just beyond that edge; use vertical TO-220 footprints with straight legs, tabs facing the edge, wall plane about 0.5 mm beyond the board edge so no lead bending is needed. BR1's broad face sits about 1 mm farther out and needs a thicker pad (or a tapped aluminum bar behind all three parts). Keep M3 screw holes, washers and the clearance around each tab in the board outline. The tabs touch a surface at earth potential. The wall is protective earth and the hot side runs from 120 V mains (about 170 V peak), so this is basic insulation to earth, not the 8 mm hot/cold separation (that one is the moat). Rule for Rev 0: keep at least 2.0 mm, tolerance stack included, from any hot-side copper to the wall plane, and let the insulating pads overhang each tab by at least that much. Measured on the board (2026-12-27): nearest copper is the BR1 pads and the 3 mm VBUS stubs at 2.2 mm from the wall plane (0.5 mm beyond the board edge); D1/Q1 pads 2.8 mm; HOT_GND pour 3.5 mm. Worst case with 0.5 mm of board and standoff tolerance is about 1.7 mm, so hold the board to the wall plane within +/-0.25 mm. Not checked against the standard; if this is ever certified, move the row up 1 mm or open the wall gap.
- **Noise:** the Q1 tab swings 165 V at 20 kHz against a grounded wall, a few tens of pF through the pad. That is common-mode noise into PE. A thicker pad lowers it but raises thermal resistance; isolated-tab packages (TO-220F style) avoid the pad at the cost of worse thermal performance. Check at bring-up.
- **Heat (rough, unchecked):** a few watts each at the wheel and sewing-machine currents (Q1 conduction plus switching, D1 forward drop, bridge). Measure case temperatures at bring-up before sizing a bigger plate.

### Stock hardware (from photos taken 2026-12-22)
- **Foot controller:** label "CONTROLLER MODEL 4C-316B, 110 V, 50/60 Hz, 1.5 A, made in Taiwan". Inside is the board marked SM-032: an NXP BT136-600E triac (Q1, TO-220, 600 V, 4 A class), a blue glass diac (D1), a slide pot (marked 0-9) as the speed control, two red film capacitors (C1, C2, about 0.1 uF 250 V, one of them likely the snubber across the triac with R2), R1, R2, and an unfitted C3 footprint. The slider is pushed by a bent wire hook on a spring-loaded pedal arm. The whole board, pot included, is at mains potential (plain mains traces on the underside). The pad marked "G" on the board is not confirmed to be earth.
- **Speed control is open loop:** a triac phase-control dimmer, fired on both half-cycles of the mains. It has no speed feedback, so speed sags with load and shifts with line voltage.
- **Machine-side power socket:** a keyed 4-pin gold-pin socket with a yellow caution label on the head, with a green earth wire to a screw beside it. What the four pins connect to is unknown. Plan: read the resistance between each pair of pins with a multimeter (before opening the motor). It may show whether the field and armature windings are already separate (relevant to Rev 0a).
- **Motor:** TS TM-1150 (nameplate in earlier notes), thick cable through a rubber boot, two mounting studs.
- **Drivetrain (as photographed):** Gates PowerGrip toothed belts, a black toothed jackshaft pulley with spokes, a small aluminum pulley of about 11 teeth, a slotted tensioner bracket. The black plastic jackshaft pulley has chipped or cracked teeth at one side. Watch it, since the tach magnets would go on it.
- **Handwheel clutch:** the brass-ringed knob is marked LOOSE and POSITIVE (Sailrite PAT 7438009) for bobbin winding. In the loose position the handwheel turns without driving the needle. The needle-index magnet must be on the part that stays locked to the needle, not on a handwheel that can disengage. Check this before choosing the magnet position.
- **Photos:** kept outside the repo (they show hands and the workshop). Source: `Photos-1-001 (13).zip` in the user's Downloads.

### Dev-environment continuity for the lathe
- Same STM32G4 family, so peripherals (TIM1/HRTIM, COMP/DAC, ADC) carry over.
- Keep a portable control core separate from board-specific code. Planned layout: `firmware/common`, `firmware/sewing`, `hw/`, `docs/`, `tools/`.
- Reproducible builds (pinned toolchain versions) and vendored KiCad symbol/footprint libraries so a project from 2026 still opens in 2046. Not yet created.

### Bench safety
- Bring up the mains-referenced board behind an **isolation transformer** (see Needs verification), with a current-limited source or series lamp for first power-up.

### Bring-up checklist

**0. Insulation checks with a megger, before any mains power (do these with the controller board disconnected).**
- **Never connect the board:** 500 V across the semiconductors or the isolated parts can destroy them. Disconnect the motor and cord from the board first. Discharge anything you tested before touching it.
- **Motors:** each winding to the frame at 500 V DC (500-1000 V for the 240 V lathe motor): the wheel motor, the Sailrite motor and the 10EE motor. Armature and field separately, brushes lifted if you can. Aim for hundreds of megohms or more; a reading that is only a few megohms, or that falls while the voltage is applied, means damp or carbon-tracked insulation. Do the 10EE motor before anything else on the lathe.
- **Map the inlet module tabs first (before any wiring, unplugged):** the TE Corcom 4-6609959-3 (kept 2026-12-25) shows four rear blades in its CAD, which appear to come from its voltage-selection hardware (interconnection block / conversion clip). With the selector in the 115 V position and the switch on, use continuity to find which rear tabs connect to the C14 line, neutral and earth blades. Mark them and wire only those to J1; leave the others open and insulated, or jumpered exactly as the datasheet shows for 115 V. Then continue with the checks below.
- **Cord, inlet and box:** with the switch on, L and N to PE (the box) at 500 V. Check that the inlet's earth tab really is bonded to the box (continuity, not megohms).
- **Insulating pads on the heatsink wall (Q1, D1, BR1):** tab to box at 500 V with the leads shorted together and the part not yet connected to the board, or before soldering. This is the safety-critical one, since the tabs sit at switching-node and bus potential.
- **Record:** reading, voltage, date, temperature and humidity for each item, in `docs/`, so a later drop is visible. A formal hipot test is not needed for a one-off build.

**1. MUST DO: tune the gate drive resistors with a scope (R2, R3, R4) before running the motor at real bus voltage.**
The values on the schematic (R2 10 ohm turn-on, R3 4.7 ohm turn-off, R4 10 k pull-down) came from the Gemini design and were never simulated or measured.
They are starting points only. Do not treat them as final, and do not skip this step because the board "works".
- **Setup:** use a low bus voltage first (variac behind the isolation transformer, or a bench supply into the bus), a dummy load or the motor locked out, and a short low-inductance probe connection at the MOSFET (probe tip on the gate, ground spring on the source).
  `HOT_GND` floats with the mains, so an ordinary scope ground clip on it is only safe behind the isolation transformer. Otherwise use an isolated or differential probe.
- **Look at:** gate-to-source voltage at turn-on and turn-off (ringing, overshoot past the supply, and the Miller plateau), drain-to-source overshoot at turn-off, and the drain slew rate.
- **Adjust:** raise R2 if the gate rings or the drain edge is harsh; lower R3 if turn-off is slow or the drain voltage kicks the gate back up; confirm R4 holds the gate low with the driver unpowered.
  Re-check at every bus voltage step up to high line (about 187 V on the bus), since overshoot grows with voltage and the 250 V FET has thin margin.
- **Record:** the final values and a scope capture in `docs/`, then update the schematic script and this file.
- **Layout dependency:** the results depend on gate-loop length. Repeat the check on the real PCB, not just the prototype wiring.

**2. Other first-power checks (in order, after item 0):** continuity and isolation between `HOT_GND` and `GND`; the aux rails (+5 V, +15 V isolated, +3.3 V) with the bridge unpowered, including the 15 V brick output at its real light load (expect near 15 V, not high);
the PWM line held low at reset; the current-sense zero reading at no load; then the overcurrent trip (COMP3) with the threshold set low.

**3. Calibrate the armature voltage channel (VSW_SENSE, section G) once the bus is up.**
- With the motor off (FET never switched), measure the bus with a multimeter (behind the isolation transformer) and read the ADC. Do it at two bus voltages if you can (variac at about 60 V and at full line): the two points give gain and offset.
- Store the gain and offset in the settings (same flash scheme as the needle stops, firmware README). Also check the amplifier's zero: with VSW at 0 V (FET held on, no current) the reading should be about 0.
- The divider is 0.1% (R22-R25) so one gain trim is enough. Check it again after any change of U4 or the divider.
- Why: at 20 balance-wheel rpm the back-EMF is only about 10 V, so a 1% gain error (1.6 V at 165 V) would be around 15% of it.

**4. Baseline with the stock triac control before swapping it out.**
- With the machine still on its original triac control at full pedal, measure the balance-wheel rpm (index pulses or a stopwatch on stitches) at nominal line, and note the line voltage. Do the same under a typical sewing load and at the slowest controllable speed.
- Compare against the new controller at the same pedal positions: top speed, speed sag under load, and the slowest steady speed. The sim says top speed should be within a few percent of the triac with 470 uF; this measures it for real.
- Also record the stock motor's behavior (no-load rpm and current) so the sim motor values (Ra, La, Ke, J) can be replaced with measured ones.

## Sewing-machine packaging and connectors (decided 2026-12-25)
Scope: sewing machine only. The wheel and lathe get their own packaging later.
- **Aluminum box** with the hot parts (Q1, D1, BR1) bolted to a wall as described under "Enclosure and heat removal".
- **Mains:** IEC inlet module (switch + fuse) on the box; J1 on the board is wired to it.
- **Motor connector only (existing 4-pin plug and socket, kept; updated 2026-12-25).** The pedal cord is cut and its stock plug goes on a new motor cord (J2: M+ / M-, up to about 165 V DC).
- **Detectors: no plug-and-socket connector (no M12/M8).** The shielded sensor cable (3.3 V, GND, tach A, tach B, needle index = 5 conductors plus shield) is hard-wired to the sensors at the machine end with strain relief. At the box end it goes through a cable gland and is made removable there: the five wires and the shield drain wire plug into J4 (JST XH 6-pin; pin 6 = shield, tied to GND on the board). Pedal cable: reuse an existing 3-conductor cord from the stock foot control (3.3 V, GND, wiper); not purchased. Sensor cable (unshielded, soft and finely stranded because the machine tilts back often for bobbin access): Tensility 30-03096 (DigiKey 839-30-03096-ND), 6 x 26 AWG, 26-strand tinned copper, TPU jacket, 300 V, 5.7 mm OD (datasheet checked 2026-12-25: TPU polyether 85A jacket, 26 x 0.08 mm strands, PVC conductor insulation 1.3 mm OD, flexing rated -20 to 105 C, oil and UV resistant), order 2 m at $4.87 per metre (about $9.74; confirmed on the DigiKey page 2026-12-25, 1,813 m in stock); the TPU jacket was chosen over PVC for flex life, cold and oil resistance. The Lapp 302406 (PVC) and the shielded Alpha Wire 6306 SL005 (7/32 stranding) were rejected. J4 pin 6 (shield) becomes a spare. Route with a clamped loose loop at the hinge. Two glands, one per cable. Gland: Jacob 50.007 PABSSW (PG7 nylon, 3-6.5 mm; M12 alternate 50007M12BSSW), DigiKey 2291-50.007PABSSW-ND, 424 in stock at $1.40 on 2026-12-25 (from a page screenshot), 8 mm thread length. Saves roughly $30-40 of connectors (unpriced estimate).
- **Pedal: no connector.** The pedal cable goes through a cable gland with a clamp and is wired to the board terminals inside the box.
- **Switches and LEDs on the box:** needle-mode switch, SET button, FAULT LED and status LED (windows or panel LEDs). Power switch is part of the inlet module.
- **USB** (Nucleo ST-LINK) is for programming and telemetry only; use a short service opening or panel-mount extension, not required in normal use.
- Internals: board on stand-offs with the Nucleo end toward the switch/LED panel; 8 mm hot/cold creepage; cable clamps on the pedal cable.
- Board connectors for the box: J3 pedal (hard-wired), J7 front panel (needle mode, SET, FAULT and STATUS LEDs; FAULT on PC7, STATUS on PA12; series resistors R16, R31 on the board); J4 detectors (hard-wired cable) and J2 motor (existing plug) go to the machine.
- **Separate cords for motor and detectors** (noise: 165 V chopped at 20 kHz would couple onto the tach/index lines; safety: hot vs cold side and 8 mm creepage; keying: the motor plug must not fit the sensor socket).
  - **Motor cord:** M+, M-, and earth to the motor frame. Cable rated at least 300 V, kept short. Shield optional; if used, ground it at the box end only.
  - **Detector cord:** 3.3 V, GND, tach A, tach B, index (5 conductors). Shielded; twist tach A and B with the ground. Shield to GND at the box end only (no ground loop). Use flexible multistrand cable, with strain relief at both ends and a small service loop at the machine end.
  - **Sensor cable colour code (Tensility 30-03096, same colours at both ends):** J4 pin 1 3V3 = red, pin 2 tach A = yellow, pin 3 tach B = blue, pin 4 INDEX = green, pin 5 GND = black, pin 6 (spare, was shield) = white.
  - **Routing:** keep the two cords apart by at least a few centimetres where possible; cross at right angles where they must meet.
  - **Plugs:** for now the motor cord may reuse the stock 4-pin plug cut from the old pedal cord (pins GND, M+, M-, NC per the user's inspection of the machine socket: green, black and white wires visible going to it, fourth pin unconnected; the pin-to-wire mapping is not recorded, so copy the stock pedal plug's color order. The green wire may go to the earth screw beside the socket rather than a pin. The plug is not locking and was not designed for 165 V DC, so treat it as temporary). Later: a locking, shrouded motor connector. No part number for the stock plug was found online.
- Open: whether to reuse the Sailrite 4-pin socket (pin-to-wire mapping not recorded); gland thread size vs box hole; confirm PA12 in CubeMX; J3 is a JST XH header (a screw terminal may suit the pedal cable better).

## Wiring the panel LEDs and switches to the board (plan, 2026-12-25)
All of this is cold side (3.3 V logic). All front-panel parts share one short harness (about 15-20 cm of 6 conductors of 26 AWG stranded hookup wire) ending in a 6-pin JST XH housing with SXH crimp contacts that plugs into the single board header J7. Parts are on the box wall, so the harness only has to reach the board, not cross a hinge. Wire colours below are a suggestion.

| Board header | Pins (as on the schematic) | Panel parts | Wiring |
|---|---|---|---|
| **J7 (XH 6-pin), the single front-panel header** | 1 UP, 2 DOWN, 3 SET, 4 FAULT LED anode, 5 STATUS LED anode, 6 GND | S1 ON-OFF-ON needle toggle, S2 SET pushbutton, D2 FAULT LED, D3 STATUS LED | One 6-wire harness. Toggle: middle terminal joined to the common GND wire, one throw to pin 1 and the other to pin 2, so that toggle up = UP (swap pins 1 and 2 if the direction is wrong; centre = FREE). Pushbutton: one contact to pin 3, the other to the common GND. LEDs: anode wires to pins 4 and 5 (long lead is the anode; check the datasheet), cathodes to the common GND. Pin 6 is the one shared ground: join the switch common, pushbutton contact and both LED cathodes in a small solder splice (heat-shrunk) at the panel and run one black wire to pin 6. |
| J3 (XH 3-pin) | 1 3V3, 2 wiper, 3 GND | Pedal | Reused 3-conductor cord through a gland, wired to a 3-pin XHP housing. |
| J4 (XH 6-pin) | colour code in the sensor cable notes above | Sensor cable | Tensility 30-03096 through a gland. |

- Suggested colours for the J7 harness: pin 1 yellow, pin 2 blue, pin 3 white, pin 4 red (FAULT), pin 5 green (STATUS), pin 6 black.
- The switches and LEDs sit on the aluminum box wall, which is bonded to PE. Their contacts and leads must not touch the wall; use the LED's plastic holder and insulated switch terminals.
- Drill 4.1 mm for the LEDs (4.06 mm cutout; the Dialight 558 uses the same cutout). The switch and pushbutton hole sizes come from their datasheets (the Same Sky pushbutton is listed for 12 mm).
- Label the box: UP / FREE / DOWN beside the toggle, SET beside the button, FAULT and STATUS beside the LEDs.
- LED brightness: R16 and R31 are 330 R (about 3.9 mA red, 3.6 mA green). The Dialight 558 red and green parts have similar mcd per mA (10 mcd at 20 mA and 16 mcd at 25 mA), so roughly 2 mcd each by simple scaling; the datasheet curves were not checked. The first picks (Bivar PM3RD, 2 mcd at 20 mA) were rejected as far too dim.
- Not on the BOM: 26 AWG stranded hookup wire (several colours), heat shrink, and wire ferrules or crimp tooling; the XH housings and contacts are already on the order list (contacts: 30 for about 19 needed).

## Rev 0 pin map corrections to the Gemini design (verified 2026-12-24)
- Telemetry goes over **LPUART1 on PA2/PA3** (the ST-LINK virtual COM port), not USART2.
- The PA15/TIM2 tach input was dropped. PA15 is JTDI and shares Morpho solder bridges. Tach is PB6/PB7 (TIM4) with index on PB10.
- The LM393/trimpot BKIN path is replaced by the internal **COMP3** with **DAC3_CH1** as the reference, routed to TIM1 break (BKCMP6E) and blanked with TIM1_OC5. Checked against RM0440 Rev 9. PB12 BKIN stays free as an optional external break.
- Nucleo power: a 12 V rail would exceed VIN's 7-12 V limit. Resolved by feeding **E5V from the 5 V rail** (set JP5 to E5V, pins 5-6; power the board before plugging in USB).
- The Nucleo's ADC reference (JP8) may default to its on-board ~3.25 V reference. Set it to VDD for ratiometric pedal and current readings. Check on the physical board.

## Potter's wheel (Brent, 1/3 hp PMDC): parts that differ from the sewing machine (note 2026-12-25)
The sewing-machine parts are sized for about 1-2 A at the line. The wheel is a separate build; do not carry these over. Figures are estimates: read the motor nameplate (voltage, amps) first.
- **Line current at full load:** about 4-5 A rms (about 250 W shaft, roughly 360 W in at 70% efficiency, power factor 0.6-0.7 with the bus capacitor).
- **Fuse:** 2 A is too small; the 3.15 A noted earlier is borderline. Likely a 6.3 A slow-blow (T), chosen from the nameplate current.
- **Inrush NTC:** the sewing machine part (RT1, TDK B57237S0509M000) is 5 A max, too small for 4-5 A continuous. Use a larger NTC, or a relay that bypasses it after start-up.
- **Bridge (GBU8J-E3/45, 8 A):** adequate, but check heat sinking at 4-5 A.
- **Inlet module (10 A, 120 VAC):** adequate.
- **Q1 / D1 heat:** more loss at 4-5 A than at 1-2 A, so recheck the aluminum box heat sinking.
- **Firmware current trip:** 12-15 A (the Brent value); fuse and trip do different jobs (wiring vs motor).
- **Wet environment:** sealed box with gaskets and glands, no vent holes on top, mounted off the floor, drip loops, GFCI outlet. Check the inlet module's filter leakage current (Y capacitors) against the GFCI trip threshold.
- **Open:** nameplate current and voltage, motor Ra/La/Ke/J, and whether the existing connector and cord suit the wheel's motor current.

## 10EE path (deferred)

- **Front end:** a passive 240 V bridge (about 310-340 V DC) plus a **brake chopper and dump resistor** is the recommended
  starting point. It avoids a grid-tied AFE, keeps peak stress lower on 70-year-old insulation, and the motor only needs 230 V.
  A boost-PFC chip (UCC28180) or a bidirectional totem-pole AFE stays optional.
- **Armature stage:** 4-quadrant H-bridge, sized for 12 A continuous and 25-30 A peak.
- **Field:** a second PWM channel (115 V / 0.97 A, down to about 0.25-0.30 A for 4000 RPM) with a **field-loss interlock** that kills armature PWM if field current falls below about 0.2 A.
- **Series stabilizing field:** likely bypassed with a fast digital current loop.
- **Position:** a magnetic Hall sensor pair on the spindle-lock detent ring (about 20 teeth, **count it**) for electronic lead-screw threading stops. Two discrete sensors spaced (k + 1/4) tooth pitch apart give quadrature. Use input-capture (reciprocal period) timing at low speed. Keep the ELSR microswitch as an independent hard stop on BKIN.
- **Safety:** 2-pole contactor upstream tied to the E-stop; dv/dt output choke and slowed gate edges.
- **Interim idea:** drive the F3R2C's TB2 analog reference from the STM32 to develop the position and threading logic on the real lathe at low power.

### Motor go/no-go before investing
1. Visual check of commutator and brushes.
2. Cold shunt-field resistance, expected about 95-110 ohms.
3. **Bar-to-bar voltage-drop test** on the armature (1-2 A DC, within about 5% across bar pairs).
4. **Megger** (borrow from a friend): 500 V on the armature, 250 V on the 115 V field. Above 5 M is acceptable for this age, above 100 M is good. If it reads low, lift the brushes and retest.
The bar-to-bar and megger tests are the two real showstoppers. None of these has been run yet.

## Brent wheel repair notes (from the start of the conversation)

The wheel was repaired, not replaced. The motor was fine (K224 brushes with plenty of life, clean commutator).
The problems were the pedal's linear slide pot and its LO/HI trim discs. Fixes were DeoxIT F5 on the carbon track and
turning the blue LO disc clockwise a few degrees. Belt slip under load was addressed with tensioning and cleaning. The speed control is
an analog SCR phase-angle drive with back-EMF/IR compensation and no tach. The controller here is the long-term replacement.

## Needs verification (my review, not from the conversation)

- **50 uF film DC-link cap looks too small.** At about 0.9 A average bus current, 120 Hz ripple is roughly
  I / (2 f C) = 0.9 / (120 x 50 uF), about 150 V. The bus would sag far below the motor's needs each half-cycle, and the Brent at
  3-4 A is worse. The Gemini claim that the universal motor "doesn't mind" is doubtful. Size it from ripple and peak-current requirements
  (hundreds of uF) or accept a long-life electrolytic.
- **Series current sensor placement:** the TMCS1100 sits between motor negative and SW_NODE, so its primary swings with
  the 20 kHz switch node. Check its isolation and common-mode (CMTI) limits for this location against the datasheet.
- **Neutral-referenced hot side:** the board's bus is tied to the mains neutral and not isolated from earth. Use an
  isolation transformer for bring-up, as the conversation advised.
- Part numbers and prices were generated by the assistant and should be checked against DigiKey/Mouser before ordering.
- The 10EE "series stabilizing field" and "thyratron-era WiaD" claims come from Gemini and should be confirmed with the motor and the lathe manual.

## Open questions / next steps

- Measure the actual Sailrite motor winding resistance (armature and, if split, field). Nameplate now photographed and confirmed: TS Sewing Motor TM-1150, 2 poles, 110 V, 1.5 A, input 150 W, output 75 W, AC 50/60 Hz, 6600/6000 rpm (50/60 Hz). No manufacturer datasheet found; retailer listings (Sailrite, Solent Sew) give the same figures.
- Order or build Rev 1 (BOM in the conversation, pp. 121-133).
- Write STM32G4 firmware setup: TIM1 PWM + COMP3 break, ADC1 triggered at PWM midpoint, TIM4 tach and encoder, COMP3/DAC3 (see `hw/rev0/PINMAP.md`).
- Rev 0 schematic: drawn (see `hw/README.md`). Open choices: bus-cap type and size (about 400 uF equivalent), FET voltage margin (consider 300-400 V parts).
- Create project symbol/footprint libraries for parts missing from stock KiCad: TMCS1100, UCC5350, DRV5023, SIHP15N50E, STPSC10G065DY, V150LA20AP, ROE-0515S (footprint).
- Count the 10EE spindle-lock teeth; borrow a megger and run the armature tests.

## PE tied to cold GND (2026-12-29)

PE no longer touches the hot side of the board. J1 is a 2-position terminal (L, N). The inlet's earth goes by wire to the aluminum box, and a second earth wire goes from the box to J6, a 1-position terminal on the cold side (NE corner, near H2) tied directly to cold GND. R17, C15 (Y2) and every PE track are gone. Why: the board is not in the fault-current path (the old PE trace was 0.25 mm), no part straddles the moat for PE, and the hipot test is hot to box. Consequences: cold GND is earthed, so common-mode noise from the Q1 tab and any PC earth difference through the ST-LINK USB cable can return through GND. Check ISENSE/COMP3 and ADC readings for 20 kHz pickup at bring-up. To float the cold side again, leave the J6 wire off (or put a 1M in series with it). J6's part: KiCad has no 1-pin MKDS footprint, so fp/sewing.pretty has a 1-pin copy of the 2-pin one; a 1-position Phoenix part is unverified (fallback: a 2-position terminal with both pins on GND, or a ring lug on an M3 standoff).
