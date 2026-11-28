#include "std_testcase.h"

#include <wchar.h>

static void func_1()
{
    int * data;

    data = NULL;
    goto source;
source:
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
    goto sink;
sink:

    ;  
}

static void func_2()
{
    int * data;

    data = NULL;
    goto source;
source:
    data = (int *)malloc(100*sizeof(int));
    if (data == NULL) {exit(-1);}
    {
        size_t i;
        for(i = 0; i < 100; i++)
        {
            data[i] = 5;
        }
    }

    goto sink;
sink:

    printIntLine(data[0]);

}

void func_3()
{
    func_1();
    func_2();
}
