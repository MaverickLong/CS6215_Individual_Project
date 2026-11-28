#include "std_testcase.h"

#include <wchar.h>

void func_1()
{
    long * data;

    data = NULL;
    switch(6)
    {
    case 6:
        data = (long *)malloc(100*sizeof(long));
        if (data == NULL) {exit(-1);}
        {
            size_t i;
            for(i = 0; i < 100; i++)
            {
                data[i] = 5L;
            }
        }

        free(data);
        break;
    default:

        printLine("text");
        break;
    }
    switch(7)
    {
    case 7:

        printLongLine(data[0]);

        break;
    default:

        printLine("text");
        break;
    }
}
