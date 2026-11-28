#include "std_testcase.h"

#include <wchar.h>

static void func_1()
{
    wchar_t * data;

    data = NULL;
    if(globalReturnsTrue())
    {
        data = (wchar_t *)malloc(100*sizeof(wchar_t));
        if (data == NULL) {exit(-1);}
        wmemset(data, L'A', 100-1);
        data[100-1] = L'\0';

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
    wchar_t * data;

    data = NULL;
    if(globalReturnsTrue())
    {
        data = (wchar_t *)malloc(100*sizeof(wchar_t));
        if (data == NULL) {exit(-1);}
        wmemset(data, L'A', 100-1);
        data[100-1] = L'\0';

        free(data);
    }
    if(globalReturnsTrue())
    {

        ;  
    }
}

static void func_3()
{
    wchar_t * data;

    data = NULL;
    if(globalReturnsFalse())
    {

        printLine("text");
    }
    else
    {
        data = (wchar_t *)malloc(100*sizeof(wchar_t));
        if (data == NULL) {exit(-1);}
        wmemset(data, L'A', 100-1);
        data[100-1] = L'\0';

    }
    if(globalReturnsTrue())
    {

        printWLine(data);

    }
}

static void func_4()
{
    wchar_t * data;

    data = NULL;
    if(globalReturnsTrue())
    {
        data = (wchar_t *)malloc(100*sizeof(wchar_t));
        if (data == NULL) {exit(-1);}
        wmemset(data, L'A', 100-1);
        data[100-1] = L'\0';

    }
    if(globalReturnsTrue())
    {

        printWLine(data);

    }
}

void func_5()
{
    func_1();
    func_2();
    func_3();
    func_4();
}
