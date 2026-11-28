#include "std_testcase.h"

#include <wchar.h>

static int staticFive = 5;

void func_1()
{
    twoIntsStruct * data;

    data = NULL;
    if(staticFive==5)
    {
        data = (twoIntsStruct *)malloc(100*sizeof(twoIntsStruct));
        if (data == NULL) {exit(-1);}
        {
            size_t i;
            for(i = 0; i < 100; i++)
            {
                data[i].intOne = 1;
                data[i].intTwo = 2;
            }
        }

        free(data);
    }
    if(staticFive==5)
    {

        printStructLine(&data[0]);

    }
}
