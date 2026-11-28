#include "std_testcase.h"

#include <wchar.h>

static void func_1()
{
    int64_t * data;

    data = NULL;
    if(globalReturnsTrueOrFalse())
    {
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
    }
    else
    {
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
    }
    if(globalReturnsTrueOrFalse())
    {

        ;  
    }
    else
    {

        ;  
    }
}

static void func_2()
{
    int64_t * data;

    data = NULL;
    if(globalReturnsTrueOrFalse())
    {
        data = (int64_t *)malloc(100*sizeof(int64_t));
        if (data == NULL) {exit(-1);}
        {
            size_t i;
            for(i = 0; i < 100; i++)
            {
                data[i] = 5LL;
            }
        }

    }
    else
    {
        data = (int64_t *)malloc(100*sizeof(int64_t));
        if (data == NULL) {exit(-1);}
        {
            size_t i;
            for(i = 0; i < 100; i++)
            {
                data[i] = 5LL;
            }
        }

    }
    if(globalReturnsTrueOrFalse())
    {

        printLongLongLine(data[0]);

    }
    else
    {

        printLongLongLine(data[0]);

    }
}

void func_3()
{
    func_1();
    func_2();
}
