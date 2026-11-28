#include "std_testcase.h"

#include <wchar.h>

static void func_1()
{
    char * data;

    data = NULL;
    if(globalReturnsTrue())
    {
        data = (char *)malloc(100*sizeof(char));
        if (data == NULL) {exit(-1);}
        memset(data, 'A', 100-1);
        data[100-1] = '\0';

        free(data);
    }
    if(globalReturnsFalse())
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
    if(globalReturnsTrue())
    {
        data = (char *)malloc(100*sizeof(char));
        if (data == NULL) {exit(-1);}
        memset(data, 'A', 100-1);
        data[100-1] = '\0';

        free(data);
    }
    if(globalReturnsTrue())
    {

        ;  
    }
}

static void func_3()
{
    char * data;

    data = NULL;
    if(globalReturnsFalse())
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
    if(globalReturnsTrue())
    {

        printLine(data);

    }
}

static void func_4()
{
    char * data;

    data = NULL;
    if(globalReturnsTrue())
    {
        data = (char *)malloc(100*sizeof(char));
        if (data == NULL) {exit(-1);}
        memset(data, 'A', 100-1);
        data[100-1] = '\0';

    }
    if(globalReturnsTrue())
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
