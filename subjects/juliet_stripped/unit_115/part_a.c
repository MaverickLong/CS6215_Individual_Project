#include "std_testcase.h"

#include <wchar.h>

static void func_1()
{
    char * data;

    data = NULL;
    switch(6)
    {
    case 6:
        data = (char *)malloc(100*sizeof(char));
        if (data == NULL) {exit(-1);}
        memset(data, 'A', 100-1);
        data[100-1] = '\0';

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
    char * data;

    data = NULL;
    switch(6)
    {
    case 6:
        data = (char *)malloc(100*sizeof(char));
        if (data == NULL) {exit(-1);}
        memset(data, 'A', 100-1);
        data[100-1] = '\0';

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
    char * data;

    data = NULL;
    switch(5)
    {
    case 6:

        printLine("text");
        break;
    default:
        data = (char *)malloc(100*sizeof(char));
        if (data == NULL) {exit(-1);}
        memset(data, 'A', 100-1);
        data[100-1] = '\0';

        break;
    }
    switch(7)
    {
    case 7:

        printLine(data);

        break;
    default:

        printLine("text");
        break;
    }
}

static void func_4()
{
    char * data;

    data = NULL;
    switch(6)
    {
    case 6:
        data = (char *)malloc(100*sizeof(char));
        if (data == NULL) {exit(-1);}
        memset(data, 'A', 100-1);
        data[100-1] = '\0';

        break;
    default:

        printLine("text");
        break;
    }
    switch(7)
    {
    case 7:

        printLine(data);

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
