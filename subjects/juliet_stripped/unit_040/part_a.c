#include "std_testcase.h"

#include <wchar.h>

static void func_1()
{
    long * data;

    data = NULL;
    switch(6)
    {
    case 6:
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
    default:

        printLine("text");
        break;
    }
    switch(8)
    {
    case 7:

        printLine("text");
        break;
    default:

        ;  
        break;
    }
}

static void func_2()
{
    long * data;

    data = NULL;
    switch(6)
    {
    case 6:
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
    default:

        printLine("text");
        break;
    }
    switch(7)
    {
    case 7:

        ;  
        break;
    default:

        printLine("text");
        break;
    }
}

static void func_3()
{
    long * data;

    data = NULL;
    switch(5)
    {
    case 6:

        printLine("text");
        break;
    default:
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
    switch(7)
    {
    case 7:

        printLongLine(data[0]);

        break;
    default:

        printLine("text");
        break;
    }
}

static void func_4()
{
    long * data;

    data = NULL;
    switch(6)
    {
    case 6:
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
    default:

        printLine("text");
        break;
    }
    switch(7)
    {
    case 7:

        printLongLine(data[0]);

        break;
    default:

        printLine("text");
        break;
    }
}

void func_5()
{
    func_1();
    func_2();
    func_3();
    func_4();
}
