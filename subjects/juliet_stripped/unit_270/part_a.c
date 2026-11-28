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
    long * data;

    data = NULL;
    if(staticReturnsTrue())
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
    long * data;

    data = NULL;
    if(staticReturnsTrue())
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
    }
    if(staticReturnsTrue())
    {

        ;  
    }
}

static void func_3()
{
    long * data;

    data = NULL;
    if(staticReturnsFalse())
    {

        printLine("text");
    }
    else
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

    }
    if(staticReturnsTrue())
    {

        printLongLine(data[0]);

    }
}

static void func_4()
{
    long * data;

    data = NULL;
    if(staticReturnsTrue())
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

    }
    if(staticReturnsTrue())
    {

        printLongLine(data[0]);

    }
}

void func_5()
{
    func_1();
    func_2();
    func_3();
    func_4();
}
