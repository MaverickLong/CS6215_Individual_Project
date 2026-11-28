#include "std_testcase.h"

#include <wchar.h>

static void func_1()
{
    long * data;

    data = NULL;
    while(1)
    {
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
        break;
    }
    while(1)
    {

        ;  
        break;
    }
}

static void func_2()
{
    long * data;

    data = NULL;
    while(1)
    {
        data = (long *)malloc(100*sizeof(long));
        if (data == NULL) {exit(-1);}
        {
            size_t i;
            for(i = 0; i < 100; i++)
            {
                data[i] = 5L;
            }
        }

        break;
    }
    while(1)
    {

        printLongLine(data[0]);

        break;
    }
}

void func_3()
{
    func_1();
    func_2();
}
