#include "std_testcase.h"

#include <wchar.h>

static void func_1()
{
    int i,k;
    char * data;

    data = NULL;
    for(i = 0; i < 1; i++)
    {
        data = (char *)malloc(100*sizeof(char));
        if (data == NULL) {exit(-1);}
        memset(data, 'A', 100-1);
        data[100-1] = '\0';

        free(data);
    }
    for(k = 0; k < 1; k++)
    {

        ;  
    }
}

static void func_2()
{
    int h,j;
    char * data;

    data = NULL;
    for(h = 0; h < 1; h++)
    {
        data = (char *)malloc(100*sizeof(char));
        if (data == NULL) {exit(-1);}
        memset(data, 'A', 100-1);
        data[100-1] = '\0';

    }
    for(j = 0; j < 1; j++)
    {

        printLine(data);

    }
}

void func_3()
{
    func_1();
    func_2();
}
