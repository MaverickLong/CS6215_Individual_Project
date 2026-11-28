#include "std_testcase.h"

#include <wchar.h>

static const int STATIC_CONST_TRUE = 1;  
static const int STATIC_CONST_FALSE = 0;  

static void func_1()
{
    long * data;

    data = NULL;
    if(STATIC_CONST_TRUE)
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
    if(STATIC_CONST_FALSE)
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
    if(STATIC_CONST_TRUE)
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
    if(STATIC_CONST_TRUE)
    {

        ;  
    }
}

static void func_3()
{
    long * data;

    data = NULL;
    if(STATIC_CONST_FALSE)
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
    if(STATIC_CONST_TRUE)
    {

        printLongLine(data[0]);

    }
}

static void func_4()
{
    long * data;

    data = NULL;
    if(STATIC_CONST_TRUE)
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
    if(STATIC_CONST_TRUE)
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
