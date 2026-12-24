# Rev 0 pin map (NUCLEO-G474RE)

Sources, checked 2026-12-24:
- **MCU alternate functions:** KiCad 10.0.6 symbol `STM32G474R_B-C-E_Tx` (pin alternates, ST-derived data).
- **Morpho pin numbers, solder bridges, jumpers:** ST **UM2505 Rev 7**, Table 16 (Morpho), Table 17 (I/O assignment), Tables 4 and 12.
  The PDF text extraction garbled some table layouts. Re-check jumper and solder-bridge defaults on the physical board.

"Verified" means it matches both sources. The COMP3 trip path was checked against **RM0440 Rev 9**. Items still marked **TO VERIFY** were not checked.

## Assigned signals

| Signal | MCU pin | Morpho | Function used | Status |
|---|---|---|---|---|
| Chopper PWM (to gate driver IN) | PA8 | CN10-23 | TIM1_CH1 | Verified |
| Motor current sense (TMCS1100 out) | PA0 | CN7-28 | ADC1_IN1 and COMP3_INP (same pin) | Verified |
| Foot pedal (3.3 V wiper) | PA1 | CN7-30 | ADC1_IN2 | Verified |
| Tach / quadrature A | PB6 | CN10-17 | TIM4_CH1 | Verified |
| Tach / quadrature B | PB7 | CN7-21 | TIM4_CH2 | Verified |
| Needle index | PB10 | CN10-25 | EXTI10 (also TIM2_CH3) | Verified |
| Run / enable switch | PB5 | CN10-29 | GPIO in, pull-up | Verified (no special function) |
| Fault LED (external) | PC7 | CN10-19 | GPIO out | Verified |
| Bus voltage sense (optional) | PB0 | CN7-34 | ADC1_IN15 | Verified |
| Heatsink NTC (optional, reserve) | PA4 | CN7-32 | ADC2_IN17 | Verified |
| Telemetry (leave to ST-LINK) | PA2 / PA3 | CN10-35 / CN10-37 | LPUART1 TX/RX via ST-LINK VCP | Verified (see corrections) |
| Spare external hardware break | PB12 | CN10-16 | TIM1_BKIN | Verified (optional) |

Power on Morpho: VIN CN7-24 (7-12 V), E5V CN7-6, 3V3 CN7-16, 5V CN7-18, GND CN7-8/19/20/22 and CN10-9/20, AGND CN10-32,
VREF+ CN10-7, IOREF CN7-12.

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
  The pedal and TMCS1100 are ratiometric to the 3.3 V supply, so set the jumper to VDD to avoid a roughly 1.5% scale error. TO VERIFY on the board.
- **VIN supply limit:** the Nucleo wants **7-12 V** on VIN. A nominal 12 V rail from an LM2940-12 can reach about 12.4 V with tolerance, which is over the limit.
  Options: regulate to 9 V for VIN, or feed E5V from a small 5 V supply. This is an open design choice for the aux supply.
- **COMP3 wiring (verified against RM0440 Rev 9, 2026-12-24):**
  - Non-inverting input: PA0 is COMP3_INP (Table 199).
  - Inverting input: INMSEL=000 selects **DAC3_CH1** (Table 200), so the trip threshold comes from the on-chip DAC3. No external reference or pin is needed. PF1 and PC0 are alternate pins only.
  - Break: comp3_out feeds TIM1 as **tim_brk_cmp6**, enabled with BKCMP6E in TIM1_AF1 (Table 269). Set the polarity bit and BKE too. The text extraction scrambled this table's row alignment, so confirm the BKCMP6 row at first bring-up.
  - Blanking: BLANKSEL=001 selects **TIM1_OC5** for COMP3 (Table 201). Use OC5 to mask the turn-on current spike.
  - Cycle-by-cycle limiting is also possible: comp3_out feeds TIM1 tim_ocref_clr2 (Table 272), which can clear OC1REF each cycle instead of a full break.
  - Result: no external trimpot or LM393 is needed. PB12/BKIN stays an optional external input.
- **Do not enable the COMP3 GPIO output** on PB7, which is also the quadrature B input.
