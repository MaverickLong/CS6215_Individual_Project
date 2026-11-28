#include "std_testcase.h"

#include <wchar.h>

static const int STATIC_CONST_TRUE = 1;  
static const int STATIC_CONST_FALSE = 0;  

static void func_1()
{
    char * data;

    data = NULL;
    if(STATIC_CONST_TRUE)
    {
        data = (char *)malloc(100*sizeof(char));
        if (data == NULL) {exit(-1);}
        memset(data, 'A', 100-1);
        data[100-1] = '\0';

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
    char * data;

    data = NULL;
    if(STATIC_CONST_TRUE)
    {
        data = (char *)malloc(100*sizeof(char));
        if (data == NULL) {exit(-1);}
        memset(data, 'A', 100-1);
        data[100-1] = '\0';

        free(data);
    }
    if(STATIC_CONST_TRUE)
    {

        ;  
    }
}

static void func_3()
{
    char * data;

    data = NULL;
    if(STATIC_CONST_FALSE)
    {

        printLine("text");
    }
    else
    {
        data = (char *)malloc(100*sizeof(char));
        if (data == NULL) {exit(-1);}
        memset(data, 'A', 100-1);
        data[100-1] = '\0';

    }
    if(STATIC_CONST_TRUE)
    {

        printLine(data);

    }
}

static void func_4()
{
    char * data;

    data = NULL;
    if(STATIC_CONST_TRUE)
    {
        data = (char *)malloc(100*sizeof(char));
        if (data == NULL) {exit(-1);}
        memset(data, 'A', 100-1);
        data[100-1] = '\0';

    }
    if(STATIC_CONST_TRUE)
    {

        printLine(data);

    }
}

void func_5()
{
    func_1();
    func_2();
    func_3();
    func_4();
}
