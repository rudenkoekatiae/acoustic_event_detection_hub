#include <stdio.h>
#include "alert_notify.h"

void alert_notify_send(const alert_event_t *event)
{
    if (event == NULL)
    {
        return;
    }

    printf("\r\n" ALERT_NOTIFY_PREFIX "{\"label\":\"%s\",\"class_id\":%d,\"prob\":%.2f}\r\n",
           event->label, event->class_id, (double)event->prob);
}
