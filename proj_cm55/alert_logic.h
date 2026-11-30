#ifndef ALERT_LOGIC_H_
#define ALERT_LOGIC_H_
#include <stdbool.h>
#define ALERT_THRESHOLD        (0.85f) 
#define ALERT_CONFIRM_COUNT    (2)
#define ALERT_COOLDOWN_OUTPUTS (50)

typedef struct {
    int   class_id;
    const char *label;
    float prob;
} alert_event_t;

void alert_logic_init(void);
bool alert_logic_update(const float *scores, int count,
                        char **labels, alert_event_t *event);

#endif