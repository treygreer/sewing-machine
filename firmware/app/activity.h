/* "Is the machine busy?" for the teach button. Teach is accepted only when the machine is quiet:
 *   - not driven: pedal up, PWM duty zero, motor current below a threshold (with hysteresis), and a
 *     hold-off after the last activity so the current has decayed and the machine is not mid-release;
 *   - not moving: no tach edge for still_ms. This also blocks teach while the wheel is being hand-turned.
 * All times are milliseconds from a free-running counter (wrap-safe). */
#ifndef ACTIVITY_H
#define ACTIVITY_H
#include <stdint.h>
#include <stdbool.h>

typedef struct {
    float    cur_on_a, cur_off_a;   /* hysteresis, amps (|current| after zero-offset removal) */
    uint32_t holdoff_ms;            /* quiet time required after the drive goes idle */
    uint32_t still_ms;              /* no tach edge for this long counts as stopped */
    bool     cur_active;
    bool     driven_seen;           /* any drive activity since last quiet period began */
    uint32_t last_driven_ms;
    uint32_t last_edge_ms;
    bool     edge_seen;
} activity_t;

void activity_init(activity_t *a);   /* defaults: on 0.15 A, off 0.10 A, hold-off 200 ms, still 250 ms */
void activity_edge(activity_t *a, uint32_t now_ms);            /* call on every tach count */
void activity_update(activity_t *a, uint32_t now_ms, bool pedal_pressed, float duty, float current_a);
bool activity_driven(const activity_t *a, uint32_t now_ms);     /* drive active, or within the hold-off */
bool activity_moving(const activity_t *a, uint32_t now_ms);     /* tach edge within still_ms */
bool activity_teach_blocked(const activity_t *a, uint32_t now_ms);
#endif
