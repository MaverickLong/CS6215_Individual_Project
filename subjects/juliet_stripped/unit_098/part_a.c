#include "std_testcase.h"

#include <wchar.h>

void func_1()
{
    long * data;

    data = NULL;
    if(GLOBAL_CONST_FIVE==5)
    {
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
    }
    if(GLOBAL_CONST_FIVE==5)
    {

        printLongLine(data[0]);

    }
}
