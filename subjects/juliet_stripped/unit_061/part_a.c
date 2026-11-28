#include "std_testcase.h"

#include <wchar.h>

void func_1(void * dataVoidPtr);

void func_2()
{
    long * data;

    data = NULL;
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
    func_1(&data);
}
