#include "activity.h"

void activity_init(activity_t *a)
{
    a->cur_on_a = 0.15f; a->cur_off_a = 0.10f;
    a->holdoff_ms = 200; a->still_ms = 250;
    a->cur_active = false; a->driven_seen = false;
    a->last_driven_ms = 0; a->last_edge_ms = 0; a->edge_seen = false;
}

void activity_edge(activity_t *a, uint32_t now_ms) { a->last_edge_ms = now_ms; a->edge_seen = true; }

void activity_update(activity_t *a, uint32_t now_ms, bool pedal_pressed, float duty, float current_a)
{
    float mag = current_a < 0 ? -current_a : current_a;
    if (a->cur_active) { if (mag < a->cur_off_a) a->cur_active = false; }
    else               { if (mag > a->cur_on_a)  a->cur_active = true; }
    if (pedal_pressed || duty > 0.0f || a->cur_active) { a->last_driven_ms = now_ms; a->driven_seen = true; }
}

bool activity_driven(const activity_t *a, uint32_t now_ms)
{
    if (a->cur_active) return true;
    return a->driven_seen && (uint32_t)(now_ms - a->last_driven_ms) < a->holdoff_ms;
}

bool activity_moving(const activity_t *a, uint32_t now_ms)
{
    return a->edge_seen && (uint32_t)(now_ms - a->last_edge_ms) < a->still_ms;
}

bool activity_teach_blocked(const activity_t *a, uint32_t now_ms)
{
    return activity_driven(a, now_ms) || activity_moving(a, now_ms);
}
