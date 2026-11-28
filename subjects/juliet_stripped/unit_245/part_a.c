#include "std_testcase.h"

#include <wchar.h>

static void func_1()
{
    int i,k;
    wchar_t * data;

    data = NULL;
    for(i = 0; i < 1; i++)
    {
        data = (wchar_t *)malloc(100*sizeof(wchar_t));
        if (data == NULL) {exit(-1);}
        wmemset(data, L'A', 100-1);
        data[100-1] = L'\0';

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
    wchar_t * data;

    data = NULL;
    for(h = 0; h < 1; h++)
    {
        data = (wchar_t *)malloc(100*sizeof(wchar_t));
        if (data == NULL) {exit(-1);}
        wmemset(data, L'A', 100-1);
        data[100-1] = L'\0';

    }
    for(j = 0; j < 1; j++)
    {

        printWLine(data);

    }
}

void func_3()
{
    func_1();
    func_2();
}
