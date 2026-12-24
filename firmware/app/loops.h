/* Control loop interfaces. Stubs: implement and add tests as the hardware comes up.
 *
 * Structure (cascaded): pedal -> speed setpoint -> speed loop (PI, ~1 kHz) -> current setpoint
 *   -> current loop (PI, 20 kHz, ADC at PWM midpoint) -> duty -> board_pwm_set_duty().
 * The COMP3 hardware trip is separate and must not depend on any of this code.
 */
#ifndef LOOPS_H
#define LOOPS_H

typedef struct { float speed_setpoint_rpm; float current_limit_a; } speed_loop_out_t;

void  speed_loop_init(void);
/* Returns the current setpoint (amps) for the current loop. */
float speed_loop_step(float speed_cmd_rpm, float speed_meas_rpm, float dt);

void  current_loop_init(void);
/* Returns duty 0.0..1.0. */
float current_loop_step(float current_cmd_a, float current_meas_a, float dt);

/* Pedal 0..1 to speed command, with deadband and curve. */
float pedal_to_speed_rpm(float pedal, float rpm_max);

/* Quadrature count delta to rpm. counts_per_rev from the tach sensor and gearing. */
float tach_counts_to_rpm(int32_t delta_counts, float dt, float counts_per_rev);
#endif
