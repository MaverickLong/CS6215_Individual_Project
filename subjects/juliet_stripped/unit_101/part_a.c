#include "std_testcase.h"

#include <wchar.h>

static int staticTrue = 1;  
static int staticFalse = 0;  

void func_1()
{
    twoIntsStruct * data;

    data = NULL;
    if(staticTrue)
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
    if(staticTrue)
    {

        printStructLine(&data[0]);

    }
}
