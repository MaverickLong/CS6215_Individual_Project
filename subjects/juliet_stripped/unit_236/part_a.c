#include "std_testcase.h"

#include <wchar.h>

static int staticFive = 5;

void func_1()
{
    int * data;

    data = NULL;
    if(staticFive==5)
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
    }
    if(staticFive==5)
    {

        printIntLine(data[0]);

    }
}
