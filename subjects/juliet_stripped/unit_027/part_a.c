#include "std_testcase.h"

#include <wchar.h>

static int staticReturnsTrue()
{
    return 1;
}

static int staticReturnsFalse()
{
    return 0;
}

static void func_1()
{
    int * data;

    data = NULL;
    if(staticReturnsTrue())
    {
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
    }
    if(staticReturnsFalse())
    {

        printLine("text");
    }
    else
    {

        ;  
    }
}

static void func_2()
{
    int * data;

    data = NULL;
    if(staticReturnsTrue())
    {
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
    }
    if(staticReturnsTrue())
    {

        ;  
    }
}

static void func_3()
{
    int * data;

    data = NULL;
    if(staticReturnsFalse())
    {

        printLine("text");
    }
    else
    {
        data = (int *)malloc(100*sizeof(int));
        if (data == NULL) {exit(-1);}
        {
            size_t i;
            for(i = 0; i < 100; i++)
            {
                data[i] = 5;
            }
        }

    }
    if(staticReturnsTrue())
    {

        printIntLine(data[0]);

    }
}

static void func_4()
{
    int * data;

    data = NULL;
    if(staticReturnsTrue())
    {
        data = (int *)malloc(100*sizeof(int));
        if (data == NULL) {exit(-1);}
        {
            size_t i;
            for(i = 0; i < 100; i++)
            {
                data[i] = 5;
            }
        }

    }
    if(staticReturnsTrue())
    {

        printIntLine(data[0]);

    }
}

void func_5()
{
    func_1();
    func_2();
    func_3();
    func_4();
}
