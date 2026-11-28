#include "std_testcase.h"

#include <wchar.h>

void func_1(twoIntsStruct * * dataPtr);

void func_2()
{
    twoIntsStruct * data;

    data = NULL;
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
    func_1(&data);
}
