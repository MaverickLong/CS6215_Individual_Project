#include "std_testcase.h"

#include <wchar.h>

static int staticTrue = 1;  
static int staticFalse = 0;  

void func_1()
{
    int * data;

    data = NULL;
    if(staticTrue)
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
    if(staticTrue)
    {

        printIntLine(data[0]);

    }
}
