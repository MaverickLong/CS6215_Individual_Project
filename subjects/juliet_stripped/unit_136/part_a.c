#include "std_testcase.h"

#include <wchar.h>

void func_1(void * dataVoidPtr);

static void func_2()
{
    wchar_t * data;

    data = NULL;
    data = (wchar_t *)malloc(100*sizeof(wchar_t));
    if (data == NULL) {exit(-1);}
    wmemset(data, L'A', 100-1);
    data[100-1] = L'\0';

    func_1(&data);
}

void func_3(void * dataVoidPtr);

static void func_4()
{
    wchar_t * data;

    data = NULL;
    data = (wchar_t *)malloc(100*sizeof(wchar_t));
    if (data == NULL) {exit(-1);}
    wmemset(data, L'A', 100-1);
    data[100-1] = L'\0';

    free(data);
    func_3(&data);
}

void func_5()
{
    func_2();
    func_4();
}
