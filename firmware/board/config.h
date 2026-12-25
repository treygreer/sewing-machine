#ifndef CONFIG_H
#define CONFIG_H

#define SYSCLK_HZ          170000000u
#define PWM_FREQ_HZ        20000u
#define PWM_ARR            ((SYSCLK_HZ / PWM_FREQ_HZ) - 1u)   /* 8499, edge-aligned */

#define DUTY_MAX_PERMILLE  800    /* about 80%: leaves 10 us of off-time per 50 us period for the VBUS sample. Overspeed is handled by a speed limit and tach vs back-EMF cross-check, not by duty */
#define CURRENT_LOOP_HZ    20000u
#define SPEED_LOOP_HZ      1000u

/* Tuning placeholders: set from bench measurements, not final values. */
#define OCP_TRIP_AMPS      0.0f   /* TODO: pick from motor and TMCS1100A2 range, then set DAC3 */
#endif
