#include "std_testcase.h"

#include <wchar.h>

void func_1()
{
    twoIntsStruct * data;

    data = NULL;
    while(1)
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
        break;
    }
    while(1)
    {

        printStructLine(&data[0]);

        break;
    }
}
