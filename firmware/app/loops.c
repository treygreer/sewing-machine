#include "loops.h"
#include "pid.h"

static pid_t_ g_speed, g_current;
static loop_gains_t g_gains;

void loops_init(const loop_gains_t *g)
{
    g_gains = *g;
    pid_init(&g_speed,   g->speed_kp,   g->speed_ki,   0.0f, g->current_max_a);
    pid_init(&g_current, g->current_kp, g->current_ki, 0.0f, g->duty_max);
}

float speed_loop_step(float speed_cmd_rpm, float speed_meas_rpm, float dt)
{
    return pid_step(&g_speed, speed_cmd_rpm, speed_meas_rpm, dt);
}

float current_loop_step(float current_cmd_a, float current_meas_a, float dt)
{
    return pid_step(&g_current, current_cmd_a, current_meas_a, dt);
}

void loops_reset(void) { pid_reset(&g_speed); pid_reset(&g_current); }

float pedal_to_speed_rpm(float pedal, float rpm_max)
{
    const float dead = 0.05f;
    if (pedal <= dead) return 0.0f;
    return (pedal - dead) / (1.0f - dead) * rpm_max;
}

float tach_counts_to_rpm(int32_t delta_counts, float dt, float counts_per_rev)
{
    return (float)delta_counts / counts_per_rev / dt * 60.0f;
}
