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
    char * data;

    data = NULL;
    if(staticReturnsTrue())
    {
        data = (char *)malloc(100*sizeof(char));
        if (data == NULL) {exit(-1);}
        memset(data, 'A', 100-1);
        data[100-1] = '\0';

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
    char * data;

    data = NULL;
    if(staticReturnsTrue())
    {
        data = (char *)malloc(100*sizeof(char));
        if (data == NULL) {exit(-1);}
        memset(data, 'A', 100-1);
        data[100-1] = '\0';

        free(data);
    }
    if(staticReturnsTrue())
    {

        ;  
    }
}

static void func_3()
{
    char * data;

    data = NULL;
    if(staticReturnsFalse())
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
    if(staticReturnsTrue())
    {

        printLine(data);

    }
}

static void func_4()
{
    char * data;

    data = NULL;
    if(staticReturnsTrue())
    {
        data = (char *)malloc(100*sizeof(char));
        if (data == NULL) {exit(-1);}
        memset(data, 'A', 100-1);
        data[100-1] = '\0';

    }
    if(staticReturnsTrue())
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
