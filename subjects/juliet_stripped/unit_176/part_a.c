#include "std_testcase.h"

#include <wchar.h>

static void func_1()
{
    wchar_t * data;

    data = NULL;
    while(1)
    {
        data = (wchar_t *)malloc(100*sizeof(wchar_t));
        if (data == NULL) {exit(-1);}
        wmemset(data, L'A', 100-1);
        data[100-1] = L'\0';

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
    wchar_t * data;

    data = NULL;
    while(1)
    {
        data = (wchar_t *)malloc(100*sizeof(wchar_t));
        if (data == NULL) {exit(-1);}
        wmemset(data, L'A', 100-1);
        data[100-1] = L'\0';

        break;
    }
    while(1)
    {

        printWLine(data);

        break;
    }
}

void func_3()
{
    func_1();
    func_2();
}
