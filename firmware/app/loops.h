/* Control loop interfaces. Stubs: implement and add tests as the hardware comes up.
 *
 * Structure (cascaded): pedal -> speed setpoint -> speed loop (PI, ~1 kHz) -> current setpoint
 *   -> current loop (PI, 20 kHz, ADC at PWM midpoint) -> duty -> board_pwm_set_duty().
 * The COMP3 hardware trip is separate and must not depend on any of this code.
 */
#ifndef LOOPS_H
#define LOOPS_H
#include <stdint.h>


typedef struct {
    float speed_kp, speed_ki;     /* amps per rpm error, amps per rpm-second */
    float current_kp, current_ki; /* duty per amp, duty per amp-second */
    float current_max_a;          /* speed-loop output clamp */
    float duty_max;               /* 0..1 */
} loop_gains_t;

void  loops_init(const loop_gains_t *g);
void  loops_reset(void);
/* Returns the current setpoint (amps) for the current loop. */
float speed_loop_step(float speed_cmd_rpm, float speed_meas_rpm, float dt);
/* Returns duty 0.0..1.0. */
float current_loop_step(float current_cmd_a, float current_meas_a, float dt);

/* Pedal 0..1 to speed command, with deadband and curve. */
float pedal_to_speed_rpm(float pedal, float rpm_max);

/* Quadrature count delta to rpm. counts_per_rev from the tach sensor and gearing. */
float tach_counts_to_rpm(int32_t delta_counts, float dt, float counts_per_rev);
#endif
