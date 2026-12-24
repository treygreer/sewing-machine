#include "needle.h"

needle_mode_t needle_mode_from_pins(bool up_low, bool down_low)
{
    if (up_low && !down_low) return NEEDLE_UP;
    if (down_low && !up_low) return NEEDLE_DOWN;
    return NEEDLE_FREE;
}

bool needle_teach(needle_cfg_t *cfg, needle_mode_t mode, bool index_acquired,
                  bool motor_running, bool pedal_pressed, int32_t counts_since_index)
{
    if (mode == NEEDLE_FREE || !index_acquired || motor_running || pedal_pressed) return false;
    if (mode == NEEDLE_UP)   { cfg->stop_up_counts = counts_since_index;   cfg->up_taught = true; }
    else                     { cfg->stop_down_counts = counts_since_index; cfg->down_taught = true; }
    return true;
}

bool needle_target(const needle_cfg_t *cfg, needle_mode_t mode, int32_t *counts)
{
    if (mode == NEEDLE_UP && cfg->up_taught)     { *counts = cfg->stop_up_counts;   return true; }
    if (mode == NEEDLE_DOWN && cfg->down_taught) { *counts = cfg->stop_down_counts; return true; }
    return false;
}
