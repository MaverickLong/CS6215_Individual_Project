#include "std_testcase.h"

#include <wchar.h>

void func_1()
{
    int * data;

    data = NULL;
    switch(6)
    {
    case 6:
        data = (int *)malloc(100*sizeof(int));
        if (data == NULL) {exit(-1);}
        {
            size_t i;
            for(i = 0; i < 100; i++)
            {
                data[i] = 5;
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

        printIntLine(data[0]);

        break;
    default:

        printLine("text");
        break;
    }
}
