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
- **PCB (placed and autorouted, 2026-12-26):** `rev0/sewing-rev0.kicad_pcb` is **generated** in two steps, both with KiCad's Python: `tools/gen_rev0_pcb.py` (outline, moat, all 71 parts placed with nets from the schematic netlist) then `tools/route_rev0.py <freerouting.jar>` (Freerouting 1.9.0 headless; needs Java 17, installed as Temurin 17 JRE; the jar is not in the repo). 202 x 122 mm, 2-layer. Result: all nets routed, `kicad-cli pcb drc` shows no violations except 11 silkscreen warnings, schematic parity clean. Hot/mains side on the left, an 8 mm moat down the middle (keepout rule areas for tracks, vias and fills), cold side and the Nucleo (plugged in from the back, as in KiCad's template) on the right. PS2, U1, U3, U4, C15 and R17 straddle the moat; their pad columns are the only crossings. Q1 and D1 are now the horizontal TO-220 footprints (schematic generator changed), in a row with BR1 on the bottom edge with tabs toward it and the M3 holes inside the outline. B.Cu has two pours: HOT_GND (hot side) and GND (cold side). To change anything: edit `PLACE`/`ROWS`/net classes in the scripts and rerun gen then route; both overwrite the board, so stop once you hand-edit in KiCad.
  Net classes used for routing: VBUS, VSW, L_F, N, the J2 and BR1 nets at 1.0 mm / 0.6 mm clearance; ground, aux rails at 0.5 / 0.25; the rest 0.25 / 0.25.
  High-current copper: `tools/widen_rev0.py` (run after the router) widens VBUS, VSW and the J2/U3 net to 3 mm and the bridge AC leg and L/N to 1.5 mm wherever DRC allows, stepping individual segments down where they hit clearance, enlarges the vias on those nets to 1.2/0.6 mm, and sets the HOT_GND pour to connect solidly to its pads. Result: VBUS 144 mm, all at 3 mm; VSW (before polish) 90 of 122 mm at 2.5-3 mm; J2/U3 net 46 mm at 3 mm and 47 mm at 2 mm. `tools/polish_rev0.py` (run last, tied to this routing) then fixes two things by hand: the VBUS link between the bridge/C1/J2 side and the C2/D1 side, which carries the whole motor current, was 13.5 mm at 1.0 mm and is now a 3 mm B.Cu path around D1's VSW pad; and U3's pin pairs are joined by solid F.Cu pours (pins 1-2 motor net, 3-4 VSW) instead of 0.75-1.5 mm stubs. Pipeline: gen_rev0_pcb, route_rev0, widen_rev0, polish_rev0. The VSW run from Q1 to D1 (was 24 mm at 1.5 mm, squeezed against the pads) is now a 3 mm F.Cu band at y = 95.5 below the Q1/D1 pad row, with a 2.5 mm stub out of Q1 (the widest that fits between its pads). VSW is now 60 mm at 3 mm and 62 mm at 2.5 mm, with 6 mm at 2 mm. No known narrow stretch is left on the motor loop; still check it warm at bring-up. Rev 0 is Sailrite only at 1 oz; the potter's wheel gets its own 4-layer board. HOT_GND relies on the B.Cu pour. Its necks were checked on 2026-12-26 by rasterizing the fill and tracks: from Q1's source pad to C2, C1, BR1 and R1 the narrowest channel is 6 mm or wider (the test failed at 8 mm), and a screenshot of the area in the KiCad GUI showed no pinch. The SMD ground pins (U1, U4 and the small caps) connect by tracks and carry little current.
  Open points:  Mains creepage is 8 mm across the moat but only the pad spacing at the straddlers (about 3 to 3.5 mm); the moat is not milled. PS2's footprint is a placeholder (pin spacing read from the RECOM drawing, check it; the part is rated 1 kV). Tab orientation against the wall (top or bottom side) is undecided; 3D heights of C1 (35 mm), PS1 and the Nucleo underneath are not checked against the enclosure; J2 (motor) is far from U3 and Q1, so the motor loop is long. Trace routing was not reviewed in the KiCad GUI.
- **Footprints:** ROE-0515S (PS2) has no footprint yet (blank; SIP4 on 2.54 mm pitch). Several others use stock names that have not been checked for fit (Phoenix terminals, GBU bridge, fuse holder, varistor).
- **Open design choices** (see `../docs/design-decisions.md`): bus cap (decided: C1 470 uF 450 V snap-in TDK B43548B5477M060, C2 2.2 uF 450 V film), aux supply (decided: PS1 Mean Well IRM-10-5 plus PS2 RECOM ROE-0515S; the transformer option was dropped),
  FET voltage rating (Q1 is 250 V on a 165 V bus), Nucleo JP8 setting.
- **Switch-node voltage channel (section G):** divider on the switch node (VSW) into an AMC0311R-Q1 isolated amplifier (single-ended, ratiometric to a 3.3 V REFIN; 3.3 V high side from an L78L33) straight to PC2. Armature voltage is VBUS minus VSW: sample VSW in the PWM off-time for VBUS and in the on-time for about 0. Not in Rev 0 on purpose: heatsink NTC (PA4).
- **Safety note:** the bridge makes HOT_GND the bus negative, which floats with the mains and is not tied to neutral or earth. Treat the motor leads, FET tab and heatsink as live. Use an isolation transformer for bring-up.
- Hall sensors (DRV5023) live on the machine, not on this board. J4 carries 3V3, GND and three open-drain signals, with pull-ups, 470 R series and 1 nF filters on the board.
