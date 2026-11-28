#include "std_testcase.h"

#include <wchar.h>

void func_1(void * dataVoidPtr);

static void func_2()
{
    int64_t * data;

    data = NULL;
    data = (int64_t *)malloc(100*sizeof(int64_t));
    if (data == NULL) {exit(-1);}
    {
        size_t i;
        for(i = 0; i < 100; i++)
        {
            data[i] = 5LL;
        }
    }

    func_1(&data);
}

void func_3(void * dataVoidPtr);

static void func_4()
{
    int64_t * data;

    data = NULL;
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
    func_3(&data);
}

void func_5()
{
    func_2();
    func_4();
}
