# Firmware (Rev 0: sewing machine / potter's wheel)

Target: **NUCLEO-G491RE** (STM32G491RET6, 170 MHz Cortex-M4F). Pin assignments are in `board/pins.h`
and come from `../hw/rev0/PINMAP.md`. Update both together.

## Status
Skeleton only. **Nothing here has been compiled or run** (no C compiler or ARM toolchain on the dev machine yet).
The hardware-independent code in `app/` is written so it can be built and tested on a PC.

## Layout
- `app/`: portable C with no ST headers. PI controller, speed loop, current loop, tach, pedal mapping. Testable on a PC.
- `board/`: everything that touches the chip. `pins.h` (pin map), `config.h` (clock, PWM, limits), `board.h` (init API).
- `tests/`: host tests (plain `assert`, no framework). Build with any C99 compiler, e.g. `cc -std=c99 -I app tests/test_pid.c app/pid.c`.

## Still to do
1. **Toolchain decision and pinning.** Options: STM32CubeIDE, or CMake + `arm-none-eabi-gcc` + ST's HAL/CMSIS. Record exact versions here (see "Dev-environment continuity" in `../docs/design-decisions.md`).
2. **Create the CubeMX project** (`.ioc`) for the G491RE from `board/pins.h`; keep generated code in a separate folder from `app/`.
3. Implement `board/board.c` (clocks, TIM1 PWM + break, COMP3/DAC3, ADC1, TIM4 encoder, EXTI10).
4. Fill in the loop stubs and add tests as each is written.

## Stored settings (flash)
The G491 has no EEPROM, so the needle stop positions live in flash. Not written yet; needs the HAL flash driver, so it waits for the CubeMX project.
- **What is stored:** the two stop positions (`stop_up_counts`, `stop_down_counts`, counts after the balance-wheel index) and their "set" flags. The learned coast lead angle stays in RAM and is not saved on every stop.
- **When it is written:** only when the set button is accepted. The set guard (`activity_set_blocked`) already requires the motor to be idle and the wheel still, which also covers the fact that a flash erase can stall the CPU for tens of milliseconds. Never erase or write flash while the motor is driven.
- **Wear:** about 10,000 erase cycles per page is far more than a few set presses over the machine's life.
- **Power-loss safety (two copies with checksum):** keep two slots, A and B, in two separate flash pages. Each slot holds a magic number, a format version, a sequence number, the two stop positions and their set flags, and a CRC-32 over everything before it.
  - **Write:** erase and program the slot that is *not* the newest valid one, with a sequence number one higher than the newest. Verify by reading it back and checking its CRC. The old slot stays untouched until the new one is good.
  - **Boot:** read both slots, discard any with a bad magic, version or CRC, and use the one with the higher sequence number (compare with wrap-around). If neither is valid, treat the stops as not set. That is the existing "not set" state, so nothing moves to a bad position.
  - A power cut during a write can only damage the slot being written, never the previous good one.
- **If the lead angle is ever persisted too:** write it rarely (on power-down or after a large change), and add it to the same slot format with a new version number.

## Design anchors (from the design doc and pin map)
- PWM 20 kHz on TIM1_CH1 (PA8). At 170 MHz, edge-aligned, ARR = 8499.
- Hardware overcurrent trip: COMP3 (PA0 input, DAC3_CH1 threshold, TIM1_OC5 blanking) into the TIM1 break input (BKCMP6E). It must stay independent of firmware.
- Max duty about 80% (set by the minimum off-time needed for the VBUS sample, not by overspeed). Overspeed protection: a speed limit plus a cross-check of tach against the back-EMF estimate, and the hardware overcurrent trip.
- Power-up order on E5V: power the board first, then plug in USB.
