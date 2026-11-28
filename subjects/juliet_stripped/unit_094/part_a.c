#include "std_testcase.h"

#include <wchar.h>

void func_1()
{
    int * data;

    data = NULL;
    while(1)
    {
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
    }
    while(1)
    {

        printIntLine(data[0]);

        break;
    }
}
