# Rev 0 pin map (NUCLEO-G491RE; originally written for the G474RE)

**Board change (2026-12-24):** the target is now the **NUCLEO-G491RE** because the G474RE was unavailable in the US. Everything below was verified for the G474RE.
Rechecked against the **STM32G491xC/xE datasheet DS13122 Rev 4** (in `docs/datasheets/`): PA8 TIM1_CH1, PA0 COMP3_INP, PA1 ADC12_IN2, PB6 TIM4_CH1, PB7 TIM4_CH2 (and COMP3_OUT, which stays disabled), PB10 EXTI, PA2/PA3 LPUART1, PC7 GPIO, PB0 ADC1_IN15, PA4 ADC2_IN17, PB12 TIM1_BKIN, and COMP3 plus DAC3 exist (four comparators, four DAC channels).
The datasheet's pin and alternate-function tables extract with scrambled row alignment, so PB7, PB12 and the ADC-input entries were read from the stacked text and are consistent with the family's standard assignments; confirm with CubeMX when the board arrives.
**TIM1 break routing:** RM0440 (all-G4 table of timer break inputs) maps comp3_out to **tim_brk_cmp6** for TIM1, so BKCMP6E is still correct on the G491. Table is family-wide.
**Board:** ST's UM2505 (already in `docs/datasheets/NUCLEO-G474RE_UM2505.pdf`) covers the whole MB1367 family: NUCLEO-G431RB, G474RE and G491RE (STM32G491RET6, 512 KB flash, 96 KB SRAM). The Morpho tables, JP5 (E5V on 5-6) and JP8 notes apply to the G491RE too, so no change to the power or jumper notes.
**Differences to remember:** the G491RE has no HRTIM and no TIM20, neither of which this design uses.

Sources, checked 2026-12-24:
- **MCU alternate functions:** KiCad 10.0.6 symbol `STM32G474R_B-C-E_Tx` (pin alternates, ST-derived data).
- **Morpho pin numbers, solder bridges, jumpers:** ST **UM2505 Rev 7**, Table 16 (Morpho), Table 17 (I/O assignment), Tables 4 and 12.
  The PDF text extraction garbled some table layouts. Re-check jumper and solder-bridge defaults on the physical board.

"Verified" means it matches both sources. The COMP3 trip path was checked against **RM0440 Rev 9**. Items still marked **TO VERIFY** were not checked.

## Assigned signals

| Signal | MCU pin | Morpho | Function used | Status |
|---|---|---|---|---|
| Chopper PWM (to gate driver IN) | PA8 | CN10-23 | TIM1_CH1 | Verified |
| Motor current sense (TMCS1123 VOUT) | PA0 | CN7-28 | ADC1_IN1 and COMP3_INP (same pin) | Verified |
| Foot pedal (3.3 V wiper) | PA1 | CN7-30 | ADC1_IN2 | Verified |
| Tach / quadrature A | PB6 | CN10-17 | TIM4_CH1 | Verified |
| Tach / quadrature B | PB7 | CN7-21 | TIM4_CH2 | Verified |
| Needle index | PB10 | CN10-25 | EXTI10 (also TIM2_CH3) | Verified |
| Fault LED (external, via J7 pin 4) | PC7 | CN10-19 | GPIO out | Verified |
| Status LED (external, via J7 pin 5) | PA12 | CN10-12 | GPIO out | Morpho table lists PA12; check in CubeMX that nothing else claims it (USB D+ is unused on this Nucleo) |
| Armature (switch-node) voltage sense, section G | PC2 | CN7-35 | ADC12_IN8 (ADC2 can sample it at the same instant as ADC1 reads current on PA0) | Verified (datasheet lists PC2 ADC12_IN8) |
| Heatsink NTC (optional, reserve) | PA4 | CN7-32 | ADC2_IN17 | Verified |
| Telemetry (leave to ST-LINK) | PA2 / PA3 | CN10-35 / CN10-37 | LPUART1 TX/RX via ST-LINK VCP | Verified (see corrections) |
| Needle mode UP (J7 pin 1, active low) | PC8 | CN10-2 | GPIO in | Verified (Morpho table; plain GPIO) |
| Needle mode DOWN (J7 pin 2, active low) | PC9 | CN10-1 | GPIO in | Verified (Morpho table; plain GPIO) |
| Set button (J7 pin 3, active low) | PC6 | CN10-4 | GPIO in | Verified (Morpho table; plain GPIO) |
| Spare external hardware break | PB12 | CN10-16 | TIM1_BKIN | Verified (optional) |

Power on Morpho: VIN CN7-24 (7-12 V), E5V CN7-6, 3V3 CN7-16, 5V CN7-18, GND CN7-8/19/20/22 and CN10-9/20, AGND CN10-32,
VREF+ CN10-7, IOREF CN7-12.

## Reserved for the Rev 0a field stage (not used in Rev 0)
Checked against the G491 datasheet text (the tables extract scrambled, so confirm in CubeMX):
- **Field PWM:** PA6 (CN10-13), TIM3_CH1 (alternate TIM16_CH1). Use TIM3 so the field chopper is not killed by the TIM1 break that protects the armature; synchronize it to TIM1 through TRGO if needed.
- **Field current sense:** PA7 (CN10-15), ADC2_IN4 and COMP2_INP, mirroring the armature's PA0 arrangement. COMP2 can feed a field-loss trip into the TIM1 break (BKCMP4E, inverted polarity), so losing field current cuts the armature drive in hardware.
- Do not use PA6 or PA7 for anything else in Rev 0.

## Pins to avoid
- **PA13, PA14** (SWD to ST-LINK), **PB3** (SWO, T_SWO), **PA15** (JTDI; Morpho CN7-17 and shared with PC0/ARD_A5 via solder bridges).
- **PA5** (LD2 user LED, default on), **PC13** (user button), **PB8** (BOOT0), **PC14/PC15, PF0/PF1** (oscillator pins).
- **PB4** is JTRST at reset; usable but I avoided it for the enable input.
- **PC4/PC5** are USART1 on the Arduino D0/D1 side; leave them out of the design.

## Corrections to the Gemini conversation
- **Virtual COM port is LPUART1 on PA2/PA3**, not USART2. Keep PA2/PA3 free either way.
- **Tach on PA15/TIM2 is dropped.** PA15 is JTDI and part of the Morpho solder-bridge sharing. All tach, quadrature and index use PB6/PB7/PB10.
- **BKIN on PB12 via LM393 is replaced** by the internal COMP3 path. PB12 stays free as an optional external break input.

## Things to set up on the Nucleo and check
- **VREF+ jumper:** the factory setting appears to supply VREF+ from the on-board reference (about 3.25 V), not VDD (UM2505 Table 4, JP8).
  The pedal is ratiometric to the 3.3 V supply, so set the jumper to VDD to avoid a roughly 1.5% scale error. (The TMCS1123 has a fixed mV/A sensitivity and its own 1.65 V zero-current reference, so it is not ratiometric.) TO VERIFY on the board.
- **Nucleo power:** fed from the 5 V aux rail into **E5V (CN7-6)**, with JP5 on pins 5-6. VIN (CN7-24, 7-12 V) is unused. Per UM2505, E5V accepts 4.75-5.25 V up to 500 mA. Power the board before connecting USB.
- **COMP3 wiring (verified against RM0440 Rev 9, 2026-12-24):**
  - Non-inverting input: PA0 is COMP3_INP (Table 199).
  - Inverting input: INMSEL=000 selects **DAC3_CH1** (Table 200), so the trip threshold comes from the on-chip DAC3. No external reference or pin is needed. PF1 and PC0 are alternate pins only.
  - Break: comp3_out feeds TIM1 as **tim_brk_cmp6**, enabled with BKCMP6E in TIM1_AF1 (Table 269). Set the polarity bit and BKE too. The text extraction scrambled this table's row alignment, so confirm the BKCMP6 row at first bring-up.
  - Blanking: BLANKSEL=001 selects **TIM1_OC5** for COMP3 (Table 201). Use OC5 to mask the turn-on current spike.
  - Cycle-by-cycle limiting is also possible: comp3_out feeds TIM1 tim_ocref_clr2 (Table 272), which can clear OC1REF each cycle instead of a full break.
  - Result: no external trimpot or LM393 is needed. PB12/BKIN stays an optional external input.
- **Do not enable the COMP3 GPIO output** on PB7, which is also the quadrature B input.
