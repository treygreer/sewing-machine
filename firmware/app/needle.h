/* Needle stop mode and teach logic (hardware independent).
 *
 * Mode switch (J7, centre-off): UP, DOWN, or FREE (no stop control). Inputs are active low with pull-ups.
 * Teach button (J8, momentary): stores the current angle as the stop position for the current mode.
 * Angles are counts after the balance-wheel index pulse (128 counts per balance-wheel turn), so they do
 * not depend on belts. See docs/design-decisions.md.
 */
#ifndef NEEDLE_H
#define NEEDLE_H
#include <stdint.h>
#include <stdbool.h>

typedef enum { NEEDLE_FREE = 0, NEEDLE_UP = 1, NEEDLE_DOWN = 2 } needle_mode_t;

typedef struct {
    int32_t stop_up_counts;     /* counts after index, to be stored in flash */
    int32_t stop_down_counts;
    bool    up_taught, down_taught;
} needle_cfg_t;

/* Switch inputs are active low. Both low (not possible on a centre-off switch) is treated as FREE. */
needle_mode_t needle_mode_from_pins(bool up_low, bool down_low);

/* Handle one teach-button press. Returns true if a position was stored; false if the press was ignored.
 * Ignored when: mode is FREE, the index has not been acquired yet, the pedal is pressed, or the machine is busy.
 * Pass activity_teach_blocked() (app/activity.h) as motor_running: it covers the drive (current, duty, hold-off)
 * and wheel motion, so hand-turning the wheel also blocks teach until it has been still for a moment. */
bool needle_teach(needle_cfg_t *cfg, needle_mode_t mode, bool index_acquired,
                  bool motor_running, bool pedal_pressed, int32_t counts_since_index);

/* Stop target for a mode, or false if FREE or not yet taught. */
bool needle_target(const needle_cfg_t *cfg, needle_mode_t mode, int32_t *counts);
#endif
