#include "std_testcase.h"

#include <wchar.h>

static void func_1()
{
    char * data;

    data = NULL;
    while(1)
    {
        data = (char *)malloc(100*sizeof(char));
        if (data == NULL) {exit(-1);}
        memset(data, 'A', 100-1);
        data[100-1] = '\0';

        free(data);
        break;
    }
    while(1)
    {

        ;  
        break;
    }
}

static void func_2()
{
    char * data;

    data = NULL;
    while(1)
    {
        data = (char *)malloc(100*sizeof(char));
        if (data == NULL) {exit(-1);}
        memset(data, 'A', 100-1);
        data[100-1] = '\0';

        break;
    }
    while(1)
    {

        printLine(data);

        break;
    }
}

void func_3()
{
    func_1();
    func_2();
}
