#include "std_testcase.h"

#include <wchar.h>

void func_1()
{
    int64_t * data;

    data = NULL;
    if(GLOBAL_CONST_FIVE==5)
    {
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
    }
    if(GLOBAL_CONST_FIVE==5)
    {

        printLongLongLine(data[0]);

    }
}
