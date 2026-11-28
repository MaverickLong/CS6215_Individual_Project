#include "std_testcase.h"

#include <wchar.h>

static const int STATIC_CONST_FIVE = 5;

static void func_1()
{
    int64_t * data;

    data = NULL;
    if(STATIC_CONST_FIVE==5)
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
    if(STATIC_CONST_FIVE!=5)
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
    int64_t * data;

    data = NULL;
    if(STATIC_CONST_FIVE==5)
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
    if(STATIC_CONST_FIVE==5)
    {

        ;  
    }
}

static void func_3()
{
    int64_t * data;

    data = NULL;
    if(STATIC_CONST_FIVE!=5)
    {

        printLine("text");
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
    if(STATIC_CONST_FIVE==5)
    {

        printLongLongLine(data[0]);

    }
}

static void func_4()
{
    int64_t * data;

    data = NULL;
    if(STATIC_CONST_FIVE==5)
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
    if(STATIC_CONST_FIVE==5)
    {

        printLongLongLine(data[0]);

    }
}

void func_5()
{
    func_1();
    func_2();
    func_3();
    func_4();
}
