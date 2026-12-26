# Hardware (KiCad)

Tooling on this laptop: **KiCad 10.0.6** (per-user install at
`C:\Users\tgreer\AppData\Local\Programs\KiCad\10.0`). CLI: `bin\kicad-cli.exe` (not on PATH).
Pin this version for the project; winget lists 10.0.9 as available, so upgrade deliberately, not automatically.

## rev0/ - sewing machine, Nucleo-based

`rev0/sewing-rev0.*` started as KiCad's built-in **STM32 Nucleo-64 Morpho** template
(`share/kicad/template/STM32_Nucleo-64_Morpho`). That gives two 2x19 Morpho sockets (CN7, CN10) and a Nucleo-64 outline
on a 2.54 mm pitch footprint. As copied it is only a shell: 4 power symbols, 2 connectors, 4 mounting holes.
`kicad-cli sch erc` reports 95 violations on the untouched template (mostly unconnected pins and off-grid endpoints).
That is the baseline noise, not a regression.

### Schematic status (2026-12-24)
`rev0/sewing-rev0.kicad_sch` is **generated** by `tools/gen_rev0_sch.py` (run it with KiCad's bundled Python, see the script header).
Edit the script, not the file, or your changes will be overwritten. It also writes `rev0/sewing-rev0.kicad_sym` (project symbols) and `rev0/sym-lib-table`.
The sheet is drawn like a hand-made one: parts are wired to each other in five boxed blocks (A mains and bus, B chopper and gate drive,
C aux power, D pedal/tach, E Nucleo). Rails are power symbols (arrow = hot side `HOT_GND`, bar = cold `GND`; `VBUS`, `+5V`, `+15V_ISO`, `+3V3`).
Net labels appear only where a signal crosses between blocks (PWM, ISENSE, PEDAL, TACH_A/B, INDEX, FAULT_LED) and at the mains tap (`L_F`, `N`) for the aux supply.
`kicad-cli sch erc` reports **0 violations**. The netlist was compared with the earlier label-only version: identical except the J4 pin order below.

**Earth reference:** R17 (1 M) in parallel with C15 (4.7 nF Y2) ties the isolated `GND` to the PE lug through net label `PE`. Not a hard bond, so the cold side stays isolated. Check leakage and touch-current limits if this ever becomes a product.

**J4 tach connector pinout:** 1 +3V3, 2 HALL_A, 3 HALL_B, 4 HALL_INDEX, 5 GND, 6 cable shield (tied to GND; with the unshielded Tensility cable pin 6 is a spare/white wire. Colours: 1 red 3V3, 2 yellow A, 3 blue B, 4 green INDEX, 5 black GND, 6 white; power on the ends so the signals fan out without crossing).

Part pinouts were checked against datasheets: UCC5350SB (SLLSER8J Table 5-1), TMCS1100 (D package), RECOM ROE (SIP4: 1 -Vin, 2 +Vin, 3 -Vout, 4 +Vout), Mean Well IRM-10 (1 AC/N, 2 AC/L, 3 -Vo, 4 +Vo, as KiCad's IRM-10 symbol).
The MOSFET, regulator and Mean Well symbols are simple project symbols; check their pin numbers against datasheets before layout.
Review the sheet in the KiCad GUI: a few text fields still sit close to wires.

### Not yet done
- **PCB (first-pass placement, 2026-12-26):** `rev0/sewing-rev0.kicad_pcb` is **generated** by `tools/gen_rev0_pcb.py` (KiCad's Python, same way as the schematic): 202 x 122 mm, 2-layer, all 71 parts placed with pad nets from the schematic netlist, **not routed** (151 airwires; the DRC finds only silkscreen warnings, and the schematic-parity check is clean). Hot/mains side on the left, an 8 mm moat down the middle (Dwgs.User only, no slot yet), cold side and Nucleo on the right. The Nucleo plugs in from the back (as in the KiCad template), so the top side above it is usable. PS1, PS2, U1, U3, U4 and C15 straddle the moat. Q1, D1 and BR1 sit in a row on the bottom edge with their tabs toward it (horizontal TO-220, M3 hole inside the outline). Edit `PLACE`/`ROWS` in the script and rerun until you start hand-editing in KiCad; after that stop running it (it overwrites the board).
  Open points: the moat is not milled and not a rule area; PS2's footprint is a placeholder (pin spacing read from the RECOM drawing, check it; only about 3.5 mm of clearance between its input and output pads, and the part is rated 1 kV); TO-220 and GBU tab orientation against the wall (top or bottom side) is undecided; trace widths, net classes and mains creepage rules are not set; 3D heights of C1 (35 mm), PS1 and the Nucleo underneath are not checked against the enclosure; J2 (motor) is far from U3 and Q1, so the motor loop is long.
- **Footprints:** ROE-0515S (PS2) has no footprint yet (blank; SIP4 on 2.54 mm pitch). Several others use stock names that have not been checked for fit (Phoenix terminals, GBU bridge, fuse holder, varistor).
- **Open design choices** (see `../docs/design-decisions.md`): bus cap (decided: C1 470 uF 450 V snap-in TDK B43548B5477M060, C2 2.2 uF 450 V film), aux supply (decided: PS1 Mean Well IRM-10-5 plus PS2 RECOM ROE-0515S; the transformer option was dropped),
  FET voltage rating (Q1 is 250 V on a 165 V bus), Nucleo JP8 setting.
- **Switch-node voltage channel (section G):** divider on the switch node (VSW) into an AMC0311R-Q1 isolated amplifier (single-ended, ratiometric to a 3.3 V REFIN; 3.3 V high side from an L78L33) straight to PC2. Armature voltage is VBUS minus VSW: sample VSW in the PWM off-time for VBUS and in the on-time for about 0. Not in Rev 0 on purpose: heatsink NTC (PA4).
- **Safety note:** the bridge makes HOT_GND the bus negative, which floats with the mains and is not tied to neutral or earth. Treat the motor leads, FET tab and heatsink as live. Use an isolation transformer for bring-up.
- Hall sensors (DRV5023) live on the machine, not on this board. J4 carries 3V3, GND and three open-drain signals, with pull-ups, 470 R series and 1 nF filters on the board.
