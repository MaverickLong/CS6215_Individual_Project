#include "std_testcase.h"

#include <wchar.h>

void func_1()
{
    int64_t * data;

    data = NULL;
    switch(6)
    {
    case 6:
        data = (int64_t *)malloc(100*sizeof(int64_t));
        if (data == NULL) {exit(-1);}
        {
            size_t i;
            for(i = 0; i < 100; i++)
            {
                data[i] = 5LL;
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

        printLongLongLine(data[0]);

        break;
    default:

        printLine("text");
        break;
    }
}
