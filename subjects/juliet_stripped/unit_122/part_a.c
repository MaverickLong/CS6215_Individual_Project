#include "std_testcase.h"

#include <wchar.h>

void func_1(void * dataVoidPtr);

void func_2()
{
    int * data;

    data = NULL;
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
    func_1(&data);
}
