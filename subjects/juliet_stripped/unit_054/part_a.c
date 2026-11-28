#include "std_testcase.h"

#include <wchar.h>

static void func_1()
{
    long * data;

    data = NULL;
    goto source;
source:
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
    goto sink;
sink:

    ;  
}

static void func_2()
{
    long * data;

    data = NULL;
    goto source;
source:
    data = (long *)malloc(100*sizeof(long));
    if (data == NULL) {exit(-1);}
    {
        size_t i;
        for(i = 0; i < 100; i++)
        {
            data[i] = 5L;
        }
    }

    goto sink;
sink:

    printLongLine(data[0]);

}

void func_3()
{
    func_1();
    func_2();
}
