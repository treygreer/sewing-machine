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
- **PCB (placed and autorouted, 2026-12-26):** `rev0/sewing-rev0.kicad_pcb` is **generated**; never hand-edit it unless you stop rerunning the scripts. Pipeline, all with KiCad's Python: `tools/gen_rev0_pcb.py` (outline, moat, 71 parts placed from the schematic netlist, plus a hand-drawn "spine" of tracks), `tools/route_rev0.py <freerouting.jar>` (Freerouting 1.9.0 headless, Java 17; the jar is not in the repo), `tools/polish_rev0.py` (U3 pin-pair pours only), `tools/widen_rev0.py`, `tools/link_bridge_dcminus.py` (run last, once). 202 x 122 mm, 2-layer, 1 oz. Result: all nets routed, DRC clean except silkscreen warnings (30), parity clean. Hot side left, 8 mm moat down the middle (keepout rule areas), cold side and the Nucleo (plugged in from the back) on the right. PS2, U1, U3, U4, C15, R17 straddle the moat. **Side-wall heat sinking:** Q1, D1 (vertical TO-220) and BR1 (GBU) stand in a row along the bottom edge, tabs/broad faces toward the edge, pins at y = H-3.3 mm. The box wall plane is 0.5 mm beyond the board edge, so the legs go straight into the board with no dog-legs. BR1's broad face is about 1 mm farther out and needs a thicker (about 1.5 mm) pad, or a tapped aluminum bar behind the pads. Hand-drawn spine (so the router cannot squeeze the motor loop): VSW 3 mm F.Cu band below the pin row and trunk up to U3, J2 net 3 mm band, VBUS 3 mm B.Cu link from D1 to BR1, and the ISENSE track from U3 pin 7 to the Nucleo (Freerouting deterministically fails it when the VBUS spine is present). B.Cu has two pours: HOT_GND and GND.
  High-current copper: `widen_rev0.py` widens VBUS, VSW and the J2/U3 net to 3 mm and the BR1 AC leg, L and N to 1.5 mm wherever DRC allows, enlarges their vias, and makes the HOT_GND pour connect solidly. Result: VBUS 228 mm all at 3 mm; J2 net 179 mm at 3 mm; VSW 126 mm at 3 mm; the remaining narrow VSW stretches (1.5 mm) are the R22 divider branch, which carries signal current only. Rev 0 is Sailrite only at 1 oz; the potter's wheel gets its own 4-layer board. HOT_GND relies on the B.Cu pour. Necks rechecked in the side-wall layout (rasterized): Q1 source to C2 5 mm or wider, to C1 5 mm, to R1 6 mm. BR1 pin 2 (bridge DC-) sits in a B.Cu pocket closed off by the VBUS link and legs; the router had tied it to Q1 with a 48 mm run at 0.5 mm, so `link_bridge_dcminus.py` removes that run and bridges the pocket to the main pour with a 3 mm F.Cu strip at x = 44 over the VBUS link (four vias at each end, 1.2/0.6 mm; the vias are still the limiting part, check them warm at bring-up). Check the motor loop warm at bring-up.
  Open points:  Mains creepage is 8 mm across the moat but only the pad spacing at the straddlers (about 3 to 3.5 mm); the moat is not milled. PS2's footprint is a placeholder (check it; rated 1 kV). Bottom-edge creepage to the wall was reviewed (2.2 mm minimum at the BR1 pads; a 2.0 mm floor is accepted for Rev 0, see design-decisions; hold the board to the wall plane within +/-0.25 mm); 3D heights of C1 (35 mm), PS1 and the Nucleo are not checked against the enclosure; J2 is far from U3 and Q1, so the motor loop is long; routing not reviewed in the KiCad GUI.
  Open points:  Mains creepage is 8 mm across the moat but only the pad spacing at the straddlers (about 3 to 3.5 mm); the moat is not milled. PS2's footprint is a placeholder (pin spacing read from the RECOM drawing, check it; the part is rated 1 kV). Tab orientation against the wall (top or bottom side) is undecided; 3D heights of C1 (35 mm), PS1 and the Nucleo underneath are not checked against the enclosure; J2 (motor) is far from U3 and Q1, so the motor loop is long. Trace routing was not reviewed in the KiCad GUI.
- **Footprints:** ROE-0515S (PS2) has no footprint yet (blank; SIP4 on 2.54 mm pitch). Several others use stock names that have not been checked for fit (Phoenix terminals, GBU bridge, fuse holder, varistor).
- **Open design choices** (see `../docs/design-decisions.md`): bus cap (decided: C1 470 uF 450 V snap-in TDK B43548B5477M060, C2 2.2 uF 450 V film), aux supply (decided: PS1 Mean Well IRM-10-5 plus PS2 RECOM ROE-0515S; the transformer option was dropped),
  FET voltage rating (Q1 is 250 V on a 165 V bus), Nucleo JP8 setting.
- **Switch-node voltage channel (section G):** divider on the switch node (VSW) into an AMC0311R-Q1 isolated amplifier (single-ended, ratiometric to a 3.3 V REFIN; 3.3 V high side from an L78L33) straight to PC2. Armature voltage is VBUS minus VSW: sample VSW in the PWM off-time for VBUS and in the on-time for about 0. Not in Rev 0 on purpose: heatsink NTC (PA4).
- **Safety note:** the bridge makes HOT_GND the bus negative, which floats with the mains and is not tied to neutral or earth. Treat the motor leads, FET tab and heatsink as live. Use an isolation transformer for bring-up.
- Hall sensors (DRV5023) live on the machine, not on this board. J4 carries 3V3, GND and three open-drain signals, with pull-ups, 470 R series and 1 nF filters on the board.
