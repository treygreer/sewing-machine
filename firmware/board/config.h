#ifndef CONFIG_H
#define CONFIG_H

#define SYSCLK_HZ          170000000u
#define PWM_FREQ_HZ        20000u
#define PWM_ARR            ((SYSCLK_HZ / PWM_FREQ_HZ) - 1u)   /* 8499, edge-aligned */

#define DUTY_MAX_PERMILLE  800    /* about 80%: leaves 10 us of off-time per 50 us period for the VBUS sample. Overspeed is handled by a speed limit and tach vs back-EMF cross-check, not by duty */
#define CURRENT_LOOP_HZ    20000u
#define SPEED_LOOP_HZ      1000u

/* Tuning placeholders: set from bench measurements, not final values. */
/* Sailrite motor current limits (decided 2026-12-31). Winding resistance measured about 18 ohm (armature + field, cold), so I^2R is
 * 40 W at the 1.5 A rating, 162 W at 3 A and 450 W at 5 A. 3 A was reached by hand-holding the handwheel with the original controller,
 * far more torque than the needle mechanism should see. Bus-cap ripple (Nichicon LGX2E471, 1.6 A rating per can) is about 1x at 2 A
 * and 1.8x at 3 A. Use these as the speed-loop output clamp (g.current_max_a). Time-based foldback from PEAK to CONT is not written yet. */
#define SAILRITE_CURRENT_PEAK_A   3.0f   /* short peaks only (seconds) */
#define SAILRITE_CURRENT_CONT_A   1.8f   /* sustained limit: motor heating and bus-cap ripple */
#define OCP_TRIP_AMPS      0.0f   /* TODO: set DAC3 for a hard trip about 4 A on the Sailrite (above the 3 A peak limit), after bench check of the U3 reading */
#endif
