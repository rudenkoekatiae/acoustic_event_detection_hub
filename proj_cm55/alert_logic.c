#include <stddef.h>
#include "alert_logic.h"
#define BACKGROUND_CLASS_ID    (0)
static int last_class_id;
static int confirm_counter;
static int cooldown_counter;
void alert_logic_init(void)
{
    last_class_id    = BACKGROUND_CLASS_ID;
    confirm_counter  = 0;
    cooldown_counter = 0;
}
bool alert_logic_update(const float *scores, int count,
                        char **labels, alert_event_t *event)
{
    if (cooldown_counter > 0)
    {
        cooldown_counter--;
    }

    int   best_id   = 0;
    float best_prob = scores[0];
    for (int i = 1; i < count; i++)
    {
        if (scores[i] > best_prob)
        {
            best_prob = scores[i];
            best_id   = i;
        }
    }

    if ((best_id == BACKGROUND_CLASS_ID) || (best_prob < ALERT_THRESHOLD))
    {
        last_class_id   = BACKGROUND_CLASS_ID;
        confirm_counter = 0;
        return false;
    }

    if (best_id == last_class_id)
    {
        confirm_counter++;
    }
    else
    {
        last_class_id   = best_id;
        confirm_counter = 1;
    }

    if ((confirm_counter >= ALERT_CONFIRM_COUNT) && (cooldown_counter == 0))
    {
        if (event != NULL)
        {
            event->class_id = best_id;
            event->label    = labels[best_id];
            event->prob     = best_prob;
        }

        cooldown_counter = ALERT_COOLDOWN_OUTPUTS;
        confirm_counter  = 0;
        return true;
    }

    return false;
}