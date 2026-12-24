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
Every connection is by net label, so the sheet reads as blocks A-E (mains/bus, chopper, aux power, field wiring, Nucleo).
`kicad-cli sch erc` reports **0 violations**, and the exported netlist was checked against the pin map. The layout is readable but not tidy; some labels overlap.

Part pinouts were checked against datasheets: UCC5350SB (SLLSER8J Table 5-1), TMCS1100 (D package), RECOM RB (single output: 1 +Vin, 2 -Vin, 5 -Vout, 6 +Vout).
The MOSFET, regulator and Mean Well symbols are simple project symbols; check their pin numbers against datasheets before layout.

### Not yet done
- **PCB:** `rev0/sewing-rev0.kicad_pcb` is still the untouched template. Update it from the schematic in the KiCad GUI (it cannot be done headless) and lay out.
- **Footprints:** RB-1215S has no footprint yet (blank). Several others use stock names that have not been checked for fit (Phoenix terminals, GBU bridge, fuse holder, varistor).
- **Open design choices** (see `../docs/design-decisions.md`): bus cap (C1 is a 470 uF placeholder), aux supply (PS1 Mean Well vs. transformer),
  FET voltage rating (Q1 is 250 V on a 165 V bus), Nucleo JP8 setting.
- **Not in Rev 0 on purpose:** bus-voltage divider (PB0) and heatsink NTC (PA4). A resistor divider from the bus would cross the isolation barrier, so it needs an isolated amplifier first.
- **Safety note:** the bridge makes HOT_GND the bus negative, which floats with the mains and is not tied to neutral or earth. Treat the motor leads, FET tab and heatsink as live. Use an isolation transformer for bring-up.
- Hall sensors (DRV5023) live on the machine, not on this board. J4 carries 3V3, GND and three open-drain signals, with pull-ups, 470 R series and 1 nF filters on the board.
