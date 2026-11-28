#include "std_testcase.h"

#include <wchar.h>

void func_1()
{
    twoIntsStruct * data;

    data = NULL;
    switch(6)
    {
    case 6:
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
    default:

        printLine("text");
        break;
    }
    switch(7)
    {
    case 7:

        printStructLine(&data[0]);

        break;
    default:

        printLine("text");
        break;
    }
}
