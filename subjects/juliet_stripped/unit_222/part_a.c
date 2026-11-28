#include "std_testcase.h"

#include <wchar.h>

static void func_1()
{
    char * data;

    data = NULL;
    if(globalTrue)
    {
        data = (char *)malloc(100*sizeof(char));
        if (data == NULL) {exit(-1);}
        memset(data, 'A', 100-1);
        data[100-1] = '\0';

        free(data);
    }
    if(globalFalse)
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
    if(globalTrue)
    {
        data = (char *)malloc(100*sizeof(char));
        if (data == NULL) {exit(-1);}
        memset(data, 'A', 100-1);
        data[100-1] = '\0';

        free(data);
    }
    if(globalTrue)
    {

        ;  
    }
}

static void func_3()
{
    char * data;

    data = NULL;
    if(globalFalse)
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
    if(globalTrue)
    {

        printLine(data);

    }
}

static void func_4()
{
    char * data;

    data = NULL;
    if(globalTrue)
    {
        data = (char *)malloc(100*sizeof(char));
        if (data == NULL) {exit(-1);}
        memset(data, 'A', 100-1);
        data[100-1] = '\0';

    }
    if(globalTrue)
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
