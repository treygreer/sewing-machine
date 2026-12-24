#include <assert.h>
#include <stdio.h>
#include "../app/needle.h"

int main(void)
{
    needle_cfg_t c = {0};
    int32_t t = -1;

    assert(needle_mode_from_pins(true, false)  == NEEDLE_UP);
    assert(needle_mode_from_pins(false, true)  == NEEDLE_DOWN);
    assert(needle_mode_from_pins(false, false) == NEEDLE_FREE);   /* centre = free */
    assert(needle_mode_from_pins(true, true)   == NEEDLE_FREE);   /* fault: treat as free */

    /* Each ignored case leaves the config untouched. */
    assert(!needle_set_stop(&c, NEEDLE_FREE, true, false, false, 10));    /* free mode */
    assert(!needle_set_stop(&c, NEEDLE_UP,   false, false, false, 10));   /* index not acquired */
    assert(!needle_set_stop(&c, NEEDLE_UP,   true,  true,  false, 10));   /* motor running */
    assert(!needle_set_stop(&c, NEEDLE_UP,   true,  false, true,  10));   /* pedal pressed */
    assert(!c.up_set && !c.down_set);
    assert(!needle_target(&c, NEEDLE_UP, &t));

    /* Valid set stores for the current mode only. */
    assert(needle_set_stop(&c, NEEDLE_UP, true, false, false, 37));
    assert(c.up_set && !c.down_set && c.stop_up_counts == 37);
    assert(needle_target(&c, NEEDLE_UP, &t) && t == 37);
    assert(!needle_target(&c, NEEDLE_DOWN, &t));
    assert(!needle_target(&c, NEEDLE_FREE, &t));
    assert(needle_set_stop(&c, NEEDLE_DOWN, true, false, false, 101));
    assert(needle_target(&c, NEEDLE_DOWN, &t) && t == 101);
    assert(c.stop_up_counts == 37);

    printf("needle tests passed\n");
    return 0;
}
