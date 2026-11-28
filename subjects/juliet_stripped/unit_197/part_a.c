#include "std_testcase.h"

#include <wchar.h>

void func_1(void * dataVoidPtr);

static void func_2()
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

    func_1(&data);
}

void func_3(void * dataVoidPtr);

static void func_4()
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
    func_3(&data);
}

void func_5()
{
    func_2();
    func_4();
}
