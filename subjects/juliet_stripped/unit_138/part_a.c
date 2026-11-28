#include "std_testcase.h"

#include <wchar.h>

static void func_1()
{
    wchar_t * data;

    data = NULL;
    if(globalReturnsTrueOrFalse())
    {
        data = (wchar_t *)malloc(100*sizeof(wchar_t));
        if (data == NULL) {exit(-1);}
        wmemset(data, L'A', 100-1);
        data[100-1] = L'\0';

        free(data);
    }
    else
    {
        data = (wchar_t *)malloc(100*sizeof(wchar_t));
        if (data == NULL) {exit(-1);}
        wmemset(data, L'A', 100-1);
        data[100-1] = L'\0';

        free(data);
    }
    if(globalReturnsTrueOrFalse())
    {

        ;  
    }
    else
    {

        ;  
    }
}

static void func_2()
{
    wchar_t * data;

    data = NULL;
    if(globalReturnsTrueOrFalse())
    {
        data = (wchar_t *)malloc(100*sizeof(wchar_t));
        if (data == NULL) {exit(-1);}
        wmemset(data, L'A', 100-1);
        data[100-1] = L'\0';

    }
    else
    {
        data = (wchar_t *)malloc(100*sizeof(wchar_t));
        if (data == NULL) {exit(-1);}
        wmemset(data, L'A', 100-1);
        data[100-1] = L'\0';

    }
    if(globalReturnsTrueOrFalse())
    {

        printWLine(data);

    }
    else
    {

        printWLine(data);

    }
}

void func_3()
{
    func_1();
    func_2();
}
